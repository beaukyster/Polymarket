"""
Whale Tracker Service
Monitors large bets and maintains whale profiles
"""

from sqlalchemy.orm import Session
from models import WhaleProfile, Bet, Market
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class WhaleTracker:
    """
    Service to identify and track whale traders
    """

    # Configuration
    WHALE_THRESHOLD = 10000.0  # $10k+ = whale
    LOOKBACK_DAYS = 30  # Analyze last 30 days
    MIN_BETS_FOR_CLASSIFICATION = 5  # Need 5+ bets to classify

    def __init__(self, db: Session):
        self.db = db

    def identify_whales(self) -> list[str]:
        """
        Scan recent bets and identify whale traders
        Returns list of whale addresses
        """
        cutoff_time = datetime.utcnow() - timedelta(days=self.LOOKBACK_DAYS)

        # Find all large bets
        whale_bets = self.db.query(Bet).filter(
            Bet.bet_size_usd >= self.WHALE_THRESHOLD,
            Bet.timestamp >= cutoff_time
        ).all()

        # Get unique trader addresses
        whale_addresses = list(set(bet.trader_address for bet in whale_bets if bet.trader_address))

        logger.info(f"Identified {len(whale_addresses)} potential whales")
        return whale_addresses

    def update_whale_profile(self, trader_address: str):
        """
        Update or create whale profile with latest stats
        """
        # Get or create profile
        profile = self.db.query(WhaleProfile).filter(
            WhaleProfile.trader_address == trader_address
        ).first()

        if not profile:
            profile = WhaleProfile(trader_address=trader_address)
            self.db.add(profile)

        # Get all bets for this whale
        all_bets = self.db.query(Bet).filter(
            Bet.trader_address == trader_address
        ).all()

        if not all_bets:
            return profile

        # Calculate total metrics
        profile.total_volume = sum(bet.bet_size_usd for bet in all_bets)
        profile.total_bets = len(all_bets)
        profile.total_markets = len(set(bet.market_id for bet in all_bets))

        # Calculate win/loss for resolved bets
        resolved_bets = []
        for bet in all_bets:
            market = self.db.query(Market).filter(Market.id == bet.market_id).first()
            if market and hasattr(market, 'resolved') and market.resolved and market.winning_outcome:
                bet.is_winner = (bet.outcome == market.winning_outcome)
                resolved_bets.append(bet)

        profile.winning_bets = len([b for b in resolved_bets if b.is_winner])
        profile.losing_bets = len([b for b in resolved_bets if not b.is_winner])
        profile.pending_bets = len(all_bets) - len(resolved_bets)

        # Calculate P&L (simplified - assuming 2:1 payout on wins)
        profile.total_profit = sum(bet.bet_size_usd for bet in resolved_bets if bet.is_winner)
        profile.total_loss = sum(bet.bet_size_usd for bet in resolved_bets if not bet.is_winner)
        profile.net_profit = profile.total_profit - profile.total_loss

        # Recent activity (30 days)
        cutoff = datetime.utcnow() - timedelta(days=30)
        recent_bets = [b for b in all_bets if b.timestamp >= cutoff]
        profile.recent_volume_30d = sum(b.bet_size_usd for b in recent_bets)
        profile.recent_bets_30d = len(recent_bets)

        recent_resolved = [b for b in recent_bets if hasattr(b, 'is_winner')]
        if recent_resolved:
            recent_wins = len([b for b in recent_resolved if b.is_winner])
            profile.recent_win_rate_30d = recent_wins / len(recent_resolved)

        # Update timestamps
        profile.last_seen = max(bet.timestamp for bet in all_bets)
        profile.last_updated = datetime.utcnow()

        # Check if still active (bet in last 7 days)
        profile.is_active = profile.last_seen >= datetime.utcnow() - timedelta(days=7)

        # Update calculated metrics (win rate, ROI, tier)
        profile.update_metrics()

        self.db.commit()

        logger.info(f"Updated whale profile: {trader_address[:8]} - {profile.tier} ({profile.win_rate:.1%})")

        return profile

    def update_all_whale_profiles(self):
        """
        Update all whale profiles in database
        """
        whale_addresses = self.identify_whales()

        updated_count = 0
        for address in whale_addresses:
            try:
                self.update_whale_profile(address)
                updated_count += 1
            except Exception as e:
                logger.error(f"Error updating whale {address}: {e}")

        logger.info(f"Updated {updated_count}/{len(whale_addresses)} whale profiles")

    def get_top_whales(self, tier: str = None, min_win_rate: float = 0.65, limit: int = 50):
        """
        Get top performing whales
        """
        query = self.db.query(WhaleProfile).filter(
            WhaleProfile.is_active == True,
            WhaleProfile.win_rate >= min_win_rate,
            WhaleProfile.total_bets >= self.MIN_BETS_FOR_CLASSIFICATION
        )

        if tier:
            query = query.filter(WhaleProfile.tier == tier)

        whales = query.order_by(
            WhaleProfile.confidence_score.desc(),
            WhaleProfile.win_rate.desc()
        ).limit(limit).all()

        return whales

    def get_whale_by_address(self, trader_address: str):
        """Get specific whale profile"""
        return self.db.query(WhaleProfile).filter(
            WhaleProfile.trader_address == trader_address
        ).first()
