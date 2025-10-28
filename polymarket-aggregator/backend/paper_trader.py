"""
Paper Trading Executor
Executes trades with fake money for testing
"""

from sqlalchemy.orm import Session
from models import TradingSignal, PaperPosition, PaperPortfolio, TradingConfig, Market
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class PaperTrader:
    """
    Executes paper trades (no real money)
    """

    def __init__(self, db: Session):
        self.db = db
        self.config = self.db.query(TradingConfig).first()
        self.portfolio = self.db.query(PaperPortfolio).first()

        if not self.config or not self.portfolio:
            raise Exception("Trading system not initialized")

    def can_execute_trade(self, signal: TradingSignal) -> tuple[bool, str]:
        """
        Check if we can execute this trade based on risk limits
        Returns (can_execute, reason)
        """
        # Check if trading is enabled
        if not self.config.enabled:
            return False, "Trading is disabled"

        # Check max positions
        if self.portfolio.open_positions >= self.config.max_positions:
            return False, f"Max positions limit reached ({self.config.max_positions})"

        # Check available capital
        if signal.recommended_size > self.portfolio.available_capital:
            return False, f"Insufficient capital (need ${signal.recommended_size:,.0f}, have ${self.portfolio.available_capital:,.0f})"

        # Check max portfolio risk
        if self.portfolio.invested_capital + signal.recommended_size > self.config.max_portfolio_risk:
            return False, f"Would exceed max portfolio risk (${self.config.max_portfolio_risk:,.0f})"

        # Check max drawdown pause
        if self.portfolio.max_drawdown_pct > self.config.max_drawdown_pct:
            return False, f"Paused due to max drawdown ({self.portfolio.max_drawdown_pct:.1f}% > {self.config.max_drawdown_pct:.1f}%)"

        # Check confidence threshold
        if signal.confidence < self.config.min_signal_confidence:
            return False, f"Signal confidence too low ({signal.confidence:.2f} < {self.config.min_signal_confidence:.2f})"

        return True, "OK"

    def execute_signal(self, signal: TradingSignal) -> PaperPosition:
        """
        Execute a trading signal (paper trading)
        """
        # Validate
        can_execute, reason = self.can_execute_trade(signal)
        if not can_execute:
            logger.warning(f"Cannot execute signal {signal.id}: {reason}")
            signal.status = "REJECTED"
            self.db.commit()
            raise Exception(reason)

        # Get current market price
        market = self.db.query(Market).filter(Market.id == signal.market_id).first()
        if not market:
            raise Exception(f"Market {signal.market_id} not found")

        entry_price = signal.target_entry_price

        # Calculate shares (simplified: $1 = 1 share at given odds)
        if signal.recommended_side == "YES":
            shares = signal.recommended_size / entry_price
        else:
            shares = signal.recommended_size / (1 - entry_price)

        # Create position
        position = PaperPosition(
            signal_id=signal.id,
            market_id=signal.market_id,
            side=signal.recommended_side,
            entry_price=entry_price,
            size=signal.recommended_size,
            shares=shares,
            current_price=entry_price,
            status="OPEN"
        )

        self.db.add(position)

        # Update signal
        signal.status = "EXECUTED"
        signal.executed = True
        signal.executed_at = datetime.utcnow()

        # Update portfolio
        self.portfolio.total_signals_executed += 1
        self.portfolio.update_metrics(self.db)

        self.db.commit()

        logger.info(f"✅ Executed: {position.side} on {market.question[:50]} - ${position.size:,.0f} @ {entry_price:.3f}")

        return position

    def update_open_positions(self):
        """
        Update all open positions with current market prices
        """
        open_positions = self.db.query(PaperPosition).filter(
            PaperPosition.status == "OPEN"
        ).all()

        for position in open_positions:
            market = self.db.query(Market).filter(Market.id == position.market_id).first()
            if not market:
                continue

            # Get current price
            if position.side == "YES":
                current_price = market.yes_price or market.current_odds or 0.5
            else:
                current_price = market.no_price or (1 - (market.current_odds or 0.5))

            position.update_current_value(current_price)

        self.db.commit()
        logger.info(f"Updated {len(open_positions)} open positions")

    def check_exit_conditions(self):
        """
        Check if any positions should be closed based on exit rules
        """
        open_positions = self.db.query(PaperPosition).filter(
            PaperPosition.status == "OPEN"
        ).all()

        closed_count = 0

        for position in open_positions:
            signal = self.db.query(TradingSignal).filter(
                TradingSignal.id == position.signal_id
            ).first()

            if not signal:
                continue

            # Check take profit
            if position.unrealized_pnl_pct >= self.config.take_profit_pct:
                position.close_position(position.current_price, "TAKE_PROFIT")
                closed_count += 1
                logger.info(f"💰 Take Profit: Closed {position.side} position on {position.market_id[:20]} at +{position.realized_pnl_pct:.1f}%")
                continue

            # Check stop loss
            if position.unrealized_pnl_pct <= -self.config.stop_loss_pct:
                position.close_position(position.current_price, "STOP_LOSS")
                closed_count += 1
                logger.warning(f"🛑 Stop Loss: Closed {position.side} position on {position.market_id[:20]} at {position.realized_pnl_pct:.1f}%")
                continue

            # Check time limit
            hours_held = (datetime.utcnow() - position.entry_time).total_seconds() / 3600
            if hours_held >= self.config.max_hold_time_hours:
                position.close_position(position.current_price, "TIME_LIMIT")
                closed_count += 1
                logger.info(f"⏰ Time Limit: Closed {position.side} position on {position.market_id[:20]} after {hours_held:.1f}h")
                continue

        if closed_count > 0:
            self.portfolio.update_metrics(self.db)
            self.db.commit()
            logger.info(f"Closed {closed_count} positions")

    def auto_execute_signals(self, max_signals: int = 5):
        """
        Automatically execute pending signals (up to max_signals)
        """
        from signal_generator import SignalGenerator

        generator = SignalGenerator(self.db)
        active_signals = generator.get_active_signals(
            min_confidence=self.config.min_signal_confidence
        )

        executed_count = 0

        for signal in active_signals[:max_signals]:
            try:
                self.execute_signal(signal)
                executed_count += 1
            except Exception as e:
                logger.error(f"Failed to execute signal {signal.id}: {e}")

        logger.info(f"Auto-executed {executed_count}/{len(active_signals)} signals")
