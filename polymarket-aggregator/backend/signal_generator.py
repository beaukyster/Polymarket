"""
Signal Generator
Generates trading signals based on whale activity
"""

from sqlalchemy.orm import Session
from models import TradingSignal, WhaleProfile, Bet, Market, TradingConfig
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class SignalGenerator:
    """
    Generates trading signals by following whale activity
    """

    def __init__(self, db: Session):
        self.db = db
        self.config = self.db.query(TradingConfig).first()

        if not self.config:
            raise Exception("Trading config not found. Run init_trading_database() first")

    def generate_whale_follow_signals(self) -> list[TradingSignal]:
        """
        Scan recent whale bets and generate follow signals
        """
        if not self.config.whale_follow_enabled:
            logger.info("Whale following disabled in config")
            return []

        signals = []

        # Look for whale bets in last 30 minutes
        cutoff_time = datetime.utcnow() - timedelta(minutes=30)

        # Get recent large bets
        recent_whale_bets = self.db.query(Bet).filter(
            Bet.bet_size_usd >= self.config.min_whale_bet_size,
            Bet.timestamp >= cutoff_time
        ).order_by(Bet.timestamp.desc()).all()

        logger.info(f"Found {len(recent_whale_bets)} recent whale bets")

        for bet in recent_whale_bets:
            # Check if we already generated a signal for this bet
            existing_signal = self.db.query(TradingSignal).filter(
                TradingSignal.market_id == bet.market_id,
                TradingSignal.whale_address == bet.trader_address,
                TradingSignal.created_at >= cutoff_time
            ).first()

            if existing_signal:
                continue  # Already signaled

            # Get whale profile
            whale = self.db.query(WhaleProfile).filter(
                WhaleProfile.trader_address == bet.trader_address
            ).first()

            if not whale:
                logger.debug(f"No profile for whale {bet.trader_address[:8] if bet.trader_address else 'unknown'}")
                continue

            # Check whale meets criteria
            if whale.win_rate < self.config.min_whale_win_rate:
                logger.debug(f"Whale {whale.trader_address[:8]} win rate too low: {whale.win_rate:.1%}")
                continue

            if whale.total_bets < self.config.min_whale_total_bets:
                logger.debug(f"Whale {whale.trader_address[:8]} insufficient history: {whale.total_bets} bets")
                continue

            if whale.confidence_score < self.config.min_signal_confidence:
                logger.debug(f"Whale {whale.trader_address[:8]} confidence too low: {whale.confidence_score:.2f}")
                continue

            # Get market details
            market = self.db.query(Market).filter(Market.id == bet.market_id).first()
            if not market or (hasattr(market, 'resolved') and market.resolved):
                continue

            # Calculate position size (use bet_size_usd)
            follow_size = min(
                bet.bet_size_usd * self.config.follow_size_ratio,  # % of whale bet
                self.config.max_follow_size,  # Cap at max
                self.config.max_position_size  # Global position limit
            )

            # Calculate target prices
            current_odds = market.yes_price if bet.outcome == "YES" else market.no_price
            if current_odds is None:
                current_odds = 0.5  # Default

            take_profit_price = current_odds * (1 + self.config.take_profit_pct / 100)
            stop_loss_price = current_odds * (1 - self.config.stop_loss_pct / 100)

            # Create signal
            signal = TradingSignal(
                market_id=bet.market_id,
                whale_address=bet.trader_address,
                signal_type="WHALE_FOLLOW",
                recommended_side=bet.outcome,
                recommended_size=follow_size,
                confidence=whale.confidence_score,
                whale_entry_price=bet.price or current_odds,
                target_entry_price=current_odds,
                target_exit_price=min(take_profit_price, 0.95),  # Cap at 95%
                stop_loss_price=max(stop_loss_price, 0.05),  # Floor at 5%
                whale_bet_size=bet.bet_size_usd,
                whale_win_rate=whale.win_rate,
                reasoning=f"Following {whale.tier} whale {whale.trader_address[:8]} with {whale.win_rate:.1%} win rate over {whale.total_bets} bets. Whale bet ${bet.bet_size_usd:,.0f} on {bet.outcome}.",
                status="PENDING",
                expires_at=datetime.utcnow() + timedelta(minutes=self.config.signal_expiry_minutes)
            )

            self.db.add(signal)
            signals.append(signal)

            logger.info(f"🐋 Generated signal: Follow {whale.trader_address[:8]} on {market.question[:50]} ({bet.outcome}) - ${follow_size:,.0f}")

        if signals:
            self.db.commit()
            logger.info(f"✅ Generated {len(signals)} new whale follow signals")

        return signals

    def expire_old_signals(self):
        """
        Mark expired signals as expired
        """
        expired = self.db.query(TradingSignal).filter(
            TradingSignal.status == "PENDING",
            TradingSignal.expires_at < datetime.utcnow()
        ).update({"status": "EXPIRED"})

        if expired > 0:
            self.db.commit()
            logger.info(f"Expired {expired} old signals")

    def get_active_signals(self, min_confidence: float = 0.0):
        """
        Get all pending signals above confidence threshold
        """
        return self.db.query(TradingSignal).filter(
            TradingSignal.status == "PENDING",
            TradingSignal.confidence >= min_confidence,
            TradingSignal.expires_at > datetime.utcnow()
        ).order_by(
            TradingSignal.confidence.desc(),
            TradingSignal.created_at.desc()
        ).all()
