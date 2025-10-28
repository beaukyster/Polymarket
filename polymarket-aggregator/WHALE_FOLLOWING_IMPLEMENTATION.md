# Whale Following Strategy - Implementation Guide

## Overview
This document provides complete implementation instructions for building an automated **Whale Following Strategy** with paper trading capabilities. The system will track large traders (whales), analyze their performance, and automatically generate trading signals to follow profitable whales.

**Paper Trading Setup**: Start with $100,000 virtual capital to test the strategy over 1-2 weeks before risking real money.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    WHALE FOLLOWING SYSTEM                    │
└─────────────────────────────────────────────────────────────┘
                              │
                ┌─────────────┼─────────────┐
                ▼             ▼             ▼
        ┌──────────┐  ┌──────────┐  ┌──────────┐
        │  WHALE   │  │  SIGNAL  │  │  PAPER   │
        │ TRACKER  │  │GENERATOR │  │ TRADING  │
        └──────────┘  └──────────┘  └──────────┘
                │             │             │
                └─────────────┴─────────────┘
                              │
                    ┌─────────┴─────────┐
                    ▼                   ▼
            ┌──────────┐        ┌──────────┐
            │ ANALYTICS│        │PORTFOLIO │
            │ DASHBOARD│        │ TRACKER  │
            └──────────┘        └──────────┘
```

---

## Phase 1: Database Schema

### New Tables Required

Add these to your existing `backend/models.py`:

```python
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

# ============================================================================
# WHALE TRACKING MODELS
# ============================================================================

class WhaleProfile(Base):
    """
    Track individual whale traders and their performance metrics
    """
    __tablename__ = "whale_profiles"
    
    id = Column(Integer, primary_key=True, index=True)
    trader_address = Column(String, unique=True, index=True, nullable=False)
    
    # Performance Metrics
    total_volume = Column(Float, default=0.0)
    total_bets = Column(Integer, default=0)
    total_markets = Column(Integer, default=0)
    
    # Win/Loss Tracking
    winning_bets = Column(Integer, default=0)
    losing_bets = Column(Integer, default=0)
    pending_bets = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)  # Percentage (0-1)
    
    # Financial Metrics
    total_profit = Column(Float, default=0.0)
    total_loss = Column(Float, default=0.0)
    net_profit = Column(Float, default=0.0)
    roi = Column(Float, default=0.0)  # Return on Investment
    
    # Recent Activity (30 days)
    recent_volume_30d = Column(Float, default=0.0)
    recent_bets_30d = Column(Integer, default=0)
    recent_win_rate_30d = Column(Float, default=0.0)
    
    # Classification
    tier = Column(String, default="UNKNOWN")  # ELITE, GOOD, AVERAGE, POOR
    confidence_score = Column(Float, default=0.0)  # 0-1 scale
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    signals = relationship("TradingSignal", back_populates="whale_profile")
    
    def update_metrics(self):
        """Recalculate all performance metrics"""
        if self.total_bets > 0:
            self.win_rate = self.winning_bets / (self.winning_bets + self.losing_bets) if (self.winning_bets + self.losing_bets) > 0 else 0
        
        if self.total_volume > 0:
            self.roi = self.net_profit / self.total_volume if self.total_volume > 0 else 0
        
        # Classify whale tier
        if self.win_rate >= 0.70 and self.total_bets >= 20:
            self.tier = "ELITE"
            self.confidence_score = 0.9
        elif self.win_rate >= 0.60 and self.total_bets >= 10:
            self.tier = "GOOD"
            self.confidence_score = 0.7
        elif self.win_rate >= 0.50:
            self.tier = "AVERAGE"
            self.confidence_score = 0.5
        else:
            self.tier = "POOR"
            self.confidence_score = 0.3


class TradingSignal(Base):
    """
    Generated trading signals based on whale activity
    """
    __tablename__ = "trading_signals"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Signal Details
    market_id = Column(String, ForeignKey("markets.id"), nullable=False)
    whale_address = Column(String, ForeignKey("whale_profiles.trader_address"), nullable=False)
    signal_type = Column(String, default="WHALE_FOLLOW")  # WHALE_FOLLOW, WHALE_EXIT, etc.
    
    # Trade Recommendation
    recommended_side = Column(String, nullable=False)  # YES or NO
    recommended_size = Column(Float, nullable=False)  # USD amount
    confidence = Column(Float, nullable=False)  # 0-1 scale
    
    # Pricing
    whale_entry_price = Column(Float, nullable=False)  # Price whale got
    target_entry_price = Column(Float, nullable=False)  # Price we want
    target_exit_price = Column(Float, nullable=True)  # Take profit price
    stop_loss_price = Column(Float, nullable=True)  # Stop loss price
    
    # Signal Context
    whale_bet_size = Column(Float, nullable=False)  # Size of whale's bet
    whale_win_rate = Column(Float, nullable=False)  # Whale's historical win rate
    reasoning = Column(Text, nullable=True)
    
    # Execution Status
    status = Column(String, default="PENDING")  # PENDING, EXECUTED, EXPIRED, REJECTED
    executed = Column(Boolean, default=False)
    executed_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    expires_at = Column(DateTime, nullable=True)  # Signal valid until
    
    # Relationships
    market = relationship("Market")
    whale_profile = relationship("WhaleProfile", back_populates="signals")
    position = relationship("PaperPosition", back_populates="signal", uselist=False)


class PaperPosition(Base):
    """
    Paper trading positions (no real money)
    """
    __tablename__ = "paper_positions"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Position Details
    signal_id = Column(Integer, ForeignKey("trading_signals.id"), nullable=False)
    market_id = Column(String, ForeignKey("markets.id"), nullable=False)
    
    # Trade Info
    side = Column(String, nullable=False)  # YES or NO
    entry_price = Column(Float, nullable=False)
    size = Column(Float, nullable=False)  # USD invested
    shares = Column(Float, nullable=False)  # Shares purchased
    
    # Current State
    current_price = Column(Float, nullable=False)
    unrealized_pnl = Column(Float, default=0.0)
    unrealized_pnl_pct = Column(Float, default=0.0)
    
    # Exit Details
    status = Column(String, default="OPEN")  # OPEN, CLOSED, STOPPED_OUT
    exit_price = Column(Float, nullable=True)
    exit_reason = Column(String, nullable=True)  # TAKE_PROFIT, STOP_LOSS, TIME_LIMIT, MANUAL
    realized_pnl = Column(Float, nullable=True)
    realized_pnl_pct = Column(Float, nullable=True)
    
    # Timestamps
    entry_time = Column(DateTime, default=datetime.utcnow, index=True)
    exit_time = Column(DateTime, nullable=True)
    
    # Relationships
    signal = relationship("TradingSignal", back_populates="position")
    market = relationship("Market")
    
    def update_current_value(self, current_market_price: float):
        """Update position with latest market price"""
        self.current_price = current_market_price
        
        if self.side == "YES":
            current_value = self.shares * current_market_price
        else:
            current_value = self.shares * (1 - current_market_price)
        
        self.unrealized_pnl = current_value - self.size
        self.unrealized_pnl_pct = (self.unrealized_pnl / self.size) * 100 if self.size > 0 else 0
    
    def close_position(self, exit_price: float, exit_reason: str):
        """Close the position and calculate realized P&L"""
        self.exit_price = exit_price
        self.exit_reason = exit_reason
        self.exit_time = datetime.utcnow()
        self.status = "CLOSED"
        
        if self.side == "YES":
            exit_value = self.shares * exit_price
        else:
            exit_value = self.shares * (1 - exit_price)
        
        self.realized_pnl = exit_value - self.size
        self.realized_pnl_pct = (self.realized_pnl / self.size) * 100 if self.size > 0 else 0


class PaperPortfolio(Base):
    """
    Overall paper trading portfolio tracking
    """
    __tablename__ = "paper_portfolio"
    
    id = Column(Integer, primary_key=True)
    
    # Capital
    initial_capital = Column(Float, default=100000.0)
    current_capital = Column(Float, default=100000.0)
    invested_capital = Column(Float, default=0.0)
    available_capital = Column(Float, default=100000.0)
    
    # Performance
    total_pnl = Column(Float, default=0.0)
    total_pnl_pct = Column(Float, default=0.0)
    
    # Position Stats
    total_positions = Column(Integer, default=0)
    open_positions = Column(Integer, default=0)
    closed_positions = Column(Integer, default=0)
    
    # Win/Loss
    winning_positions = Column(Integer, default=0)
    losing_positions = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)
    
    # Risk Metrics
    max_drawdown = Column(Float, default=0.0)
    max_drawdown_pct = Column(Float, default=0.0)
    peak_capital = Column(Float, default=100000.0)
    
    # Strategy Performance
    total_signals_generated = Column(Integer, default=0)
    total_signals_executed = Column(Integer, default=0)
    avg_signal_confidence = Column(Float, default=0.0)
    
    # Timestamps
    started_at = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def update_metrics(self, db):
        """Recalculate all portfolio metrics"""
        from sqlalchemy import func
        
        # Get all positions
        all_positions = db.query(PaperPosition).all()
        open_positions = [p for p in all_positions if p.status == "OPEN"]
        closed_positions = [p for p in all_positions if p.status == "CLOSED"]
        
        # Update position counts
        self.total_positions = len(all_positions)
        self.open_positions = len(open_positions)
        self.closed_positions = len(closed_positions)
        
        # Calculate invested capital
        self.invested_capital = sum(p.size for p in open_positions)
        self.available_capital = self.current_capital - self.invested_capital
        
        # Calculate realized P&L from closed positions
        realized_pnl = sum(p.realized_pnl for p in closed_positions if p.realized_pnl is not None)
        
        # Calculate unrealized P&L from open positions
        unrealized_pnl = sum(p.unrealized_pnl for p in open_positions)
        
        # Total P&L
        self.total_pnl = realized_pnl + unrealized_pnl
        self.current_capital = self.initial_capital + realized_pnl
        self.total_pnl_pct = (self.total_pnl / self.initial_capital) * 100 if self.initial_capital > 0 else 0
        
        # Win/Loss stats
        self.winning_positions = len([p for p in closed_positions if p.realized_pnl and p.realized_pnl > 0])
        self.losing_positions = len([p for p in closed_positions if p.realized_pnl and p.realized_pnl <= 0])
        self.win_rate = (self.winning_positions / self.closed_positions * 100) if self.closed_positions > 0 else 0
        
        # Drawdown
        if self.current_capital + unrealized_pnl > self.peak_capital:
            self.peak_capital = self.current_capital + unrealized_pnl
        
        drawdown = self.peak_capital - (self.current_capital + unrealized_pnl)
        self.max_drawdown = max(self.max_drawdown, drawdown)
        self.max_drawdown_pct = (self.max_drawdown / self.peak_capital * 100) if self.peak_capital > 0 else 0


class TradingConfig(Base):
    """
    Configuration for the trading bot
    """
    __tablename__ = "trading_config"
    
    id = Column(Integer, primary_key=True)
    
    # Global Settings
    enabled = Column(Boolean, default=False)  # Master kill switch
    paper_trading = Column(Boolean, default=True)  # Paper trading vs real money
    
    # Position Sizing
    max_position_size = Column(Float, default=2000.0)  # Max $ per trade
    max_positions = Column(Integer, default=10)  # Max concurrent positions
    position_size_pct = Column(Float, default=2.0)  # % of capital per trade
    
    # Risk Limits
    max_portfolio_risk = Column(Float, default=20000.0)  # Max $ at risk
    max_daily_loss = Column(Float, default=5000.0)  # Max $ loss per day
    max_drawdown_pct = Column(Float, default=15.0)  # Max % drawdown before pause
    
    # Signal Filtering
    min_whale_bet_size = Column(Float, default=10000.0)  # Min whale bet to follow
    min_whale_win_rate = Column(Float, default=0.65)  # Min 65% win rate
    min_whale_total_bets = Column(Integer, default=10)  # Min bet history
    min_signal_confidence = Column(Float, default=0.7)  # Min confidence to execute
    
    # Exit Rules
    take_profit_pct = Column(Float, default=10.0)  # Take profit at +10%
    stop_loss_pct = Column(Float, default=15.0)  # Stop loss at -15%
    max_hold_time_hours = Column(Integer, default=72)  # Auto-exit after 72 hours
    
    # Whale Following Specific
    follow_size_ratio = Column(Float, default=0.10)  # Follow with 10% of whale size
    max_follow_size = Column(Float, default=2000.0)  # But cap at $2000
    signal_expiry_minutes = Column(Integer, default=30)  # Signal valid for 30 min
    
    # Strategy Selection
    whale_follow_enabled = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ============================================================================
# DATABASE INITIALIZATION
# ============================================================================

def init_trading_database():
    """Initialize database with trading tables"""
    from database import engine
    Base.metadata.create_all(bind=engine)
    
    # Create default config if doesn't exist
    from database import get_db
    db = next(get_db())
    
    config = db.query(TradingConfig).first()
    if not config:
        config = TradingConfig(
            enabled=False,
            paper_trading=True,
            max_position_size=2000.0,
            min_whale_win_rate=0.65
        )
        db.add(config)
    
    # Create default portfolio if doesn't exist
    portfolio = db.query(PaperPortfolio).first()
    if not portfolio:
        portfolio = PaperPortfolio(initial_capital=100000.0)
        db.add(portfolio)
    
    db.commit()
    print("✅ Trading database initialized")
```

---

## Phase 2: Whale Tracking Service

Create new file: `backend/whale_tracker.py`

```python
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
            Bet.size >= self.WHALE_THRESHOLD,
            Bet.timestamp >= cutoff_time
        ).all()
        
        # Get unique trader addresses
        whale_addresses = list(set(bet.trader_address for bet in whale_bets))
        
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
        profile.total_volume = sum(bet.size for bet in all_bets)
        profile.total_bets = len(all_bets)
        profile.total_markets = len(set(bet.market_id for bet in all_bets))
        
        # Calculate win/loss for resolved bets
        resolved_bets = []
        for bet in all_bets:
            market = self.db.query(Market).filter(Market.id == bet.market_id).first()
            if market and market.resolved:
                bet.is_winner = (bet.outcome == market.winning_outcome)
                resolved_bets.append(bet)
        
        profile.winning_bets = len([b for b in resolved_bets if b.is_winner])
        profile.losing_bets = len([b for b in resolved_bets if not b.is_winner])
        profile.pending_bets = len(all_bets) - len(resolved_bets)
        
        # Calculate P&L (simplified - assuming 2:1 payout on wins)
        profile.total_profit = sum(bet.size for bet in resolved_bets if bet.is_winner)
        profile.total_loss = sum(bet.size for bet in resolved_bets if not bet.is_winner)
        profile.net_profit = profile.total_profit - profile.total_loss
        
        # Recent activity (30 days)
        cutoff = datetime.utcnow() - timedelta(days=30)
        recent_bets = [b for b in all_bets if b.timestamp >= cutoff]
        profile.recent_volume_30d = sum(b.size for b in recent_bets)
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
```

---

## Phase 3: Signal Generator

Create new file: `backend/signal_generator.py`

```python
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
            Bet.size >= self.config.min_whale_bet_size,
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
                logger.debug(f"No profile for whale {bet.trader_address[:8]}")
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
            if not market or market.resolved:
                continue
            
            # Calculate position size
            follow_size = min(
                bet.size * self.config.follow_size_ratio,  # % of whale bet
                self.config.max_follow_size,  # Cap at max
                self.config.max_position_size  # Global position limit
            )
            
            # Calculate target prices
            current_odds = market.current_odds if bet.outcome == "YES" else (1 - market.current_odds)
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
                whale_entry_price=bet.price,
                target_entry_price=current_odds,
                target_exit_price=min(take_profit_price, 0.95),  # Cap at 95%
                stop_loss_price=max(stop_loss_price, 0.05),  # Floor at 5%
                whale_bet_size=bet.size,
                whale_win_rate=whale.win_rate,
                reasoning=f"Following {whale.tier} whale {whale.trader_address[:8]} with {whale.win_rate:.1%} win rate over {whale.total_bets} bets. Whale bet ${bet.size:,.0f} on {bet.outcome}.",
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
```

---

## Phase 4: Paper Trading Executor

Create new file: `backend/paper_trader.py`

```python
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
            current_price = market.current_odds if position.side == "YES" else (1 - market.current_odds)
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
```

---

## Phase 5: Background Scheduler

Add to existing `backend/scheduler.py`:

```python
# Add these imports at the top
from whale_tracker import WhaleTracker
from signal_generator import SignalGenerator
from paper_trader import PaperTrader

# Add these new scheduled jobs

@scheduler.scheduled_job('interval', minutes=15)
def update_whale_profiles():
    """Update whale profiles every 15 minutes"""
    logger.info("Starting whale profile update...")
    db = next(get_db())
    try:
        tracker = WhaleTracker(db)
        tracker.update_all_whale_profiles()
        logger.info("✅ Whale profiles updated")
    except Exception as e:
        logger.error(f"Error updating whale profiles: {e}")
    finally:
        db.close()

@scheduler.scheduled_job('interval', minutes=5)
def generate_trading_signals():
    """Generate new trading signals every 5 minutes"""
    logger.info("Generating trading signals...")
    db = next(get_db())
    try:
        generator = SignalGenerator(db)
        signals = generator.generate_whale_follow_signals()
        generator.expire_old_signals()
        logger.info(f"✅ Generated {len(signals)} signals")
    except Exception as e:
        logger.error(f"Error generating signals: {e}")
    finally:
        db.close()

@scheduler.scheduled_job('interval', minutes=2)
def update_paper_positions():
    """Update paper trading positions every 2 minutes"""
    logger.info("Updating paper positions...")
    db = next(get_db())
    try:
        trader = PaperTrader(db)
        trader.update_open_positions()
        trader.check_exit_conditions()
        logger.info("✅ Paper positions updated")
    except Exception as e:
        logger.error(f"Error updating positions: {e}")
    finally:
        db.close()

@scheduler.scheduled_job('interval', minutes=10)
def auto_execute_signals():
    """Auto-execute high-confidence signals every 10 minutes"""
    logger.info("Auto-executing signals...")
    db = next(get_db())
    try:
        config = db.query(TradingConfig).first()
        if config and config.enabled:
            trader = PaperTrader(db)
            trader.auto_execute_signals(max_signals=3)
            logger.info("✅ Auto-execution complete")
        else:
            logger.info("Trading disabled, skipping auto-execution")
    except Exception as e:
        logger.error(f"Error auto-executing: {e}")
    finally:
        db.close()
```

---

## Phase 6: API Endpoints

Add to `backend/app.py`:

```python
from whale_tracker import WhaleTracker
from signal_generator import SignalGenerator
from paper_trader import PaperTrader
from models import (
    WhaleProfile, TradingSignal, PaperPosition, 
    PaperPortfolio, TradingConfig
)

# ============================================================================
# WHALE TRACKING ENDPOINTS
# ============================================================================

@app.get("/api/whales/top")
async def get_top_whales(
    tier: Optional[str] = None,
    min_win_rate: float = 0.65,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Get top performing whales"""
    tracker = WhaleTracker(db)
    whales = tracker.get_top_whales(tier=tier, min_win_rate=min_win_rate, limit=limit)
    
    return {
        "whales": [
            {
                "trader_address": w.trader_address,
                "tier": w.tier,
                "win_rate": w.win_rate,
                "total_bets": w.total_bets,
                "total_volume": w.total_volume,
                "net_profit": w.net_profit,
                "roi": w.roi,
                "confidence_score": w.confidence_score,
                "recent_bets_30d": w.recent_bets_30d,
                "recent_win_rate_30d": w.recent_win_rate_30d,
                "is_active": w.is_active,
                "last_seen": w.last_seen.isoformat()
            }
            for w in whales
        ],
        "count": len(whales)
    }

@app.get("/api/whales/{trader_address}")
async def get_whale_details(
    trader_address: str,
    db: Session = Depends(get_db)
):
    """Get detailed whale profile"""
    tracker = WhaleTracker(db)
    whale = tracker.get_whale_by_address(trader_address)
    
    if not whale:
        raise HTTPException(status_code=404, detail="Whale not found")
    
    # Get recent bets
    recent_bets = db.query(Bet).filter(
        Bet.trader_address == trader_address
    ).order_by(Bet.timestamp.desc()).limit(20).all()
    
    return {
        "profile": {
            "trader_address": whale.trader_address,
            "tier": whale.tier,
            "win_rate": whale.win_rate,
            "total_bets": whale.total_bets,
            "winning_bets": whale.winning_bets,
            "losing_bets": whale.losing_bets,
            "pending_bets": whale.pending_bets,
            "total_volume": whale.total_volume,
            "total_markets": whale.total_markets,
            "net_profit": whale.net_profit,
            "roi": whale.roi,
            "confidence_score": whale.confidence_score,
            "recent_volume_30d": whale.recent_volume_30d,
            "recent_bets_30d": whale.recent_bets_30d,
            "recent_win_rate_30d": whale.recent_win_rate_30d,
            "is_active": whale.is_active,
            "first_seen": whale.first_seen.isoformat(),
            "last_seen": whale.last_seen.isoformat()
        },
        "recent_bets": [
            {
                "market_id": b.market_id,
                "outcome": b.outcome,
                "size": b.size,
                "price": b.price,
                "timestamp": b.timestamp.isoformat()
            }
            for b in recent_bets
        ]
    }

@app.post("/api/whales/refresh")
async def refresh_whale_profiles(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Manually trigger whale profile refresh"""
    background_tasks.add_task(update_whale_profiles)
    return {"message": "Whale profile refresh started"}

# ============================================================================
# TRADING SIGNAL ENDPOINTS
# ============================================================================

@app.get("/api/signals/active")
async def get_active_signals(
    min_confidence: float = 0.0,
    signal_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get active trading signals"""
    generator = SignalGenerator(db)
    signals = generator.get_active_signals(min_confidence=min_confidence)
    
    if signal_type:
        signals = [s for s in signals if s.signal_type == signal_type]
    
    return {
        "signals": [
            {
                "id": s.id,
                "market_id": s.market_id,
                "whale_address": s.whale_address,
                "signal_type": s.signal_type,
                "recommended_side": s.recommended_side,
                "recommended_size": s.recommended_size,
                "confidence": s.confidence,
                "whale_bet_size": s.whale_bet_size,
                "whale_win_rate": s.whale_win_rate,
                "target_entry_price": s.target_entry_price,
                "target_exit_price": s.target_exit_price,
                "stop_loss_price": s.stop_loss_price,
                "reasoning": s.reasoning,
                "status": s.status,
                "created_at": s.created_at.isoformat(),
                "expires_at": s.expires_at.isoformat() if s.expires_at else None
            }
            for s in signals
        ],
        "count": len(signals)
    }

@app.get("/api/signals/history")
async def get_signal_history(
    status: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get historical signals"""
    query = db.query(TradingSignal).order_by(TradingSignal.created_at.desc())
    
    if status:
        query = query.filter(TradingSignal.status == status)
    
    signals = query.limit(limit).all()
    
    return {
        "signals": [
            {
                "id": s.id,
                "market_id": s.market_id,
                "whale_address": s.whale_address,
                "signal_type": s.signal_type,
                "recommended_side": s.recommended_side,
                "recommended_size": s.recommended_size,
                "confidence": s.confidence,
                "status": s.status,
                "executed": s.executed,
                "created_at": s.created_at.isoformat(),
                "executed_at": s.executed_at.isoformat() if s.executed_at else None
            }
            for s in signals
        ],
        "count": len(signals)
    }

@app.post("/api/signals/generate")
async def generate_signals_now(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Manually trigger signal generation"""
    background_tasks.add_task(generate_trading_signals)
    return {"message": "Signal generation started"}

# ============================================================================
# PAPER TRADING ENDPOINTS
# ============================================================================

@app.get("/api/paper/portfolio")
async def get_paper_portfolio(db: Session = Depends(get_db)):
    """Get paper trading portfolio summary"""
    portfolio = db.query(PaperPortfolio).first()
    
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not initialized")
    
    # Refresh metrics
    portfolio.update_metrics(db)
    db.commit()
    
    return {
        "initial_capital": portfolio.initial_capital,
        "current_capital": portfolio.current_capital,
        "invested_capital": portfolio.invested_capital,
        "available_capital": portfolio.available_capital,
        "total_pnl": portfolio.total_pnl,
        "total_pnl_pct": portfolio.total_pnl_pct,
        "total_positions": portfolio.total_positions,
        "open_positions": portfolio.open_positions,
        "closed_positions": portfolio.closed_positions,
        "winning_positions": portfolio.winning_positions,
        "losing_positions": portfolio.losing_positions,
        "win_rate": portfolio.win_rate,
        "max_drawdown": portfolio.max_drawdown,
        "max_drawdown_pct": portfolio.max_drawdown_pct,
        "total_signals_generated": portfolio.total_signals_generated,
        "total_signals_executed": portfolio.total_signals_executed,
        "started_at": portfolio.started_at.isoformat(),
        "last_updated": portfolio.last_updated.isoformat()
    }

@app.get("/api/paper/positions")
async def get_paper_positions(
    status: str = "OPEN",
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get paper trading positions"""
    query = db.query(PaperPosition).filter(PaperPosition.status == status)
    positions = query.order_by(PaperPosition.entry_time.desc()).limit(limit).all()
    
    return {
        "positions": [
            {
                "id": p.id,
                "market_id": p.market_id,
                "signal_id": p.signal_id,
                "side": p.side,
                "entry_price": p.entry_price,
                "current_price": p.current_price,
                "size": p.size,
                "shares": p.shares,
                "unrealized_pnl": p.unrealized_pnl,
                "unrealized_pnl_pct": p.unrealized_pnl_pct,
                "realized_pnl": p.realized_pnl,
                "realized_pnl_pct": p.realized_pnl_pct,
                "status": p.status,
                "exit_reason": p.exit_reason,
                "entry_time": p.entry_time.isoformat(),
                "exit_time": p.exit_time.isoformat() if p.exit_time else None
            }
            for p in positions
        ],
        "count": len(positions)
    }

@app.post("/api/paper/execute/{signal_id}")
async def execute_paper_trade(
    signal_id: int,
    db: Session = Depends(get_db)
):
    """Manually execute a paper trade from a signal"""
    signal = db.query(TradingSignal).filter(TradingSignal.id == signal_id).first()
    
    if not signal:
        raise HTTPException(status_code=404, detail="Signal not found")
    
    if signal.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Signal is {signal.status}, cannot execute")
    
    try:
        trader = PaperTrader(db)
        position = trader.execute_signal(signal)
        
        return {
            "message": "Trade executed successfully",
            "position": {
                "id": position.id,
                "market_id": position.market_id,
                "side": position.side,
                "size": position.size,
                "entry_price": position.entry_price
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/paper/close/{position_id}")
async def close_paper_position(
    position_id: int,
    db: Session = Depends(get_db)
):
    """Manually close a paper position"""
    position = db.query(PaperPosition).filter(PaperPosition.id == position_id).first()
    
    if not position:
        raise HTTPException(status_code=404, detail="Position not found")
    
    if position.status != "OPEN":
        raise HTTPException(status_code=400, detail=f"Position is {position.status}, cannot close")
    
    position.close_position(position.current_price, "MANUAL")
    
    portfolio = db.query(PaperPortfolio).first()
    portfolio.update_metrics(db)
    
    db.commit()
    
    return {
        "message": "Position closed successfully",
        "realized_pnl": position.realized_pnl,
        "realized_pnl_pct": position.realized_pnl_pct
    }

# ============================================================================
# TRADING CONFIG ENDPOINTS
# ============================================================================

@app.get("/api/trading/config")
async def get_trading_config(db: Session = Depends(get_db)):
    """Get trading configuration"""
    config = db.query(TradingConfig).first()
    
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")
    
    return {
        "enabled": config.enabled,
        "paper_trading": config.paper_trading,
        "max_position_size": config.max_position_size,
        "max_positions": config.max_positions,
        "position_size_pct": config.position_size_pct,
        "max_portfolio_risk": config.max_portfolio_risk,
        "max_daily_loss": config.max_daily_loss,
        "max_drawdown_pct": config.max_drawdown_pct,
        "min_whale_bet_size": config.min_whale_bet_size,
        "min_whale_win_rate": config.min_whale_win_rate,
        "min_whale_total_bets": config.min_whale_total_bets,
        "min_signal_confidence": config.min_signal_confidence,
        "take_profit_pct": config.take_profit_pct,
        "stop_loss_pct": config.stop_loss_pct,
        "max_hold_time_hours": config.max_hold_time_hours,
        "follow_size_ratio": config.follow_size_ratio,
        "max_follow_size": config.max_follow_size,
        "whale_follow_enabled": config.whale_follow_enabled
    }

@app.put("/api/trading/config")
async def update_trading_config(
    config_update: dict,
    db: Session = Depends(get_db)
):
    """Update trading configuration"""
    config = db.query(TradingConfig).first()
    
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")
    
    # Update allowed fields
    allowed_fields = [
        'enabled', 'max_position_size', 'max_positions', 'position_size_pct',
        'max_portfolio_risk', 'max_daily_loss', 'max_drawdown_pct',
        'min_whale_bet_size', 'min_whale_win_rate', 'min_whale_total_bets',
        'min_signal_confidence', 'take_profit_pct', 'stop_loss_pct',
        'max_hold_time_hours', 'follow_size_ratio', 'max_follow_size',
        'whale_follow_enabled'
    ]
    
    for field, value in config_update.items():
        if field in allowed_fields and hasattr(config, field):
            setattr(config, field, value)
    
    db.commit()
    
    return {"message": "Config updated successfully"}

@app.post("/api/trading/enable")
async def enable_trading(db: Session = Depends(get_db)):
    """Enable automated trading"""
    config = db.query(TradingConfig).first()
    config.enabled = True
    db.commit()
    return {"message": "Trading enabled", "enabled": True}

@app.post("/api/trading/disable")
async def disable_trading(db: Session = Depends(get_db)):
    """Disable automated trading (KILL SWITCH)"""
    config = db.query(TradingConfig).first()
    config.enabled = False
    db.commit()
    return {"message": "Trading disabled (kill switch activated)", "enabled": False}

# ============================================================================
# STATS & ANALYTICS ENDPOINTS
# ============================================================================

@app.get("/api/stats/performance")
async def get_performance_stats(
    days: int = 7,
    db: Session = Depends(get_db)
):
    """Get performance statistics over time"""
    from datetime import timedelta
    
    cutoff = datetime.utcnow() - timedelta(days=days)
    
    # Get closed positions
    positions = db.query(PaperPosition).filter(
        PaperPosition.status == "CLOSED",
        PaperPosition.exit_time >= cutoff
    ).all()
    
    if not positions:
        return {
            "days": days,
            "total_trades": 0,
            "winning_trades": 0,
            "losing_trades": 0,
            "win_rate": 0,
            "total_pnl": 0,
            "avg_win": 0,
            "avg_loss": 0,
            "profit_factor": 0
        }
    
    winning = [p for p in positions if p.realized_pnl > 0]
    losing = [p for p in positions if p.realized_pnl <= 0]
    
    total_profit = sum(p.realized_pnl for p in winning)
    total_loss = abs(sum(p.realized_pnl for p in losing))
    
    return {
        "days": days,
        "total_trades": len(positions),
        "winning_trades": len(winning),
        "losing_trades": len(losing),
        "win_rate": (len(winning) / len(positions) * 100) if positions else 0,
        "total_pnl": total_profit - total_loss,
        "avg_win": (total_profit / len(winning)) if winning else 0,
        "avg_loss": (total_loss / len(losing)) if losing else 0,
        "profit_factor": (total_profit / total_loss) if total_loss > 0 else 0
    }
```

---

## Phase 7: Initialize System

Create new file: `backend/init_trading.py`

```python
"""
Initialize Trading System
Run this once to set up the trading database
"""

from database import engine, get_db
from models import Base, init_trading_database
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    """Initialize the trading system"""
    
    logger.info("Initializing trading system...")
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Created database tables")
    
    # Initialize trading-specific tables
    init_trading_database()
    logger.info("✅ Initialized trading configuration")
    
    logger.info("🎉 Trading system ready!")
    logger.info("")
    logger.info("Next steps:")
    logger.info("1. Run whale tracker: python -c 'from whale_tracker import *; tracker = WhaleTracker(next(get_db())); tracker.update_all_whale_profiles()'")
    logger.info("2. Start scheduler: python scheduler.py")
    logger.info("3. View dashboard: http://localhost:3000")

if __name__ == "__main__":
    main()
```

---

## Phase 8: Testing Script

Create new file: `backend/test_trading.py`

```python
"""
Test Trading System
Validates the whale following strategy is working
"""

import sys
from database import get_db
from whale_tracker import WhaleTracker
from signal_generator import SignalGenerator
from paper_trader import PaperTrader
from models import TradingConfig, PaperPortfolio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_whale_tracking():
    """Test whale tracking functionality"""
    logger.info("\n" + "="*60)
    logger.info("TEST 1: Whale Tracking")
    logger.info("="*60)
    
    db = next(get_db())
    tracker = WhaleTracker(db)
    
    # Identify whales
    whale_addresses = tracker.identify_whales()
    logger.info(f"✅ Found {len(whale_addresses)} potential whales")
    
    # Update profiles
    tracker.update_all_whale_profiles()
    
    # Get top whales
    top_whales = tracker.get_top_whales(min_win_rate=0.60, limit=10)
    logger.info(f"✅ Found {len(top_whales)} high-performing whales")
    
    for i, whale in enumerate(top_whales[:5], 1):
        logger.info(f"  {i}. {whale.trader_address[:8]} - {whale.tier} - {whale.win_rate:.1%} WR - {whale.total_bets} bets")
    
    db.close()
    return len(top_whales) > 0

def test_signal_generation():
    """Test signal generation"""
    logger.info("\n" + "="*60)
    logger.info("TEST 2: Signal Generation")
    logger.info("="*60)
    
    db = next(get_db())
    generator = SignalGenerator(db)
    
    # Generate signals
    signals = generator.generate_whale_follow_signals()
    logger.info(f"✅ Generated {len(signals)} new signals")
    
    # Get active signals
    active = generator.get_active_signals()
    logger.info(f"✅ {len(active)} active signals pending execution")
    
    for i, signal in enumerate(active[:3], 1):
        logger.info(f"  {i}. {signal.recommended_side} @ ${signal.recommended_size:.0f} - {signal.confidence:.1%} confidence")
    
    db.close()
    return True

def test_paper_trading():
    """Test paper trading execution"""
    logger.info("\n" + "="*60)
    logger.info("TEST 3: Paper Trading")
    logger.info("="*60)
    
    db = next(get_db())
    
    # Get portfolio
    portfolio = db.query(PaperPortfolio).first()
    logger.info(f"📊 Portfolio: ${portfolio.current_capital:,.0f} capital, {portfolio.open_positions} open positions")
    
    # Get config
    config = db.query(TradingConfig).first()
    logger.info(f"⚙️  Config: Trading {'ENABLED' if config.enabled else 'DISABLED'}")
    
    # Try to execute a signal
    trader = PaperTrader(db)
    generator = SignalGenerator(db)
    active_signals = generator.get_active_signals()
    
    if active_signals:
        signal = active_signals[0]
        can_execute, reason = trader.can_execute_trade(signal)
        logger.info(f"✅ Can execute: {can_execute} ({reason})")
        
        if can_execute and config.enabled:
            try:
                position = trader.execute_signal(signal)
                logger.info(f"✅ Executed test trade: {position.side} @ ${position.size:.0f}")
            except Exception as e:
                logger.warning(f"⚠️  Could not execute: {e}")
    else:
        logger.info("ℹ️  No signals available to test execution")
    
    db.close()
    return True

def test_position_management():
    """Test position updates and exits"""
    logger.info("\n" + "="*60)
    logger.info("TEST 4: Position Management")
    logger.info("="*60)
    
    db = next(get_db())
    trader = PaperTrader(db)
    
    # Update positions
    trader.update_open_positions()
    logger.info("✅ Updated open positions with current prices")
    
    # Check exit conditions
    trader.check_exit_conditions()
    logger.info("✅ Checked exit conditions")
    
    # Get portfolio update
    portfolio = db.query(PaperPortfolio).first()
    portfolio.update_metrics(db)
    db.commit()
    
    logger.info(f"📊 Portfolio P&L: ${portfolio.total_pnl:,.2f} ({portfolio.total_pnl_pct:+.2f}%)")
    logger.info(f"📊 Win Rate: {portfolio.win_rate:.1f}%")
    logger.info(f"📊 Open: {portfolio.open_positions}, Closed: {portfolio.closed_positions}")
    
    db.close()
    return True

def run_all_tests():
    """Run all tests"""
    logger.info("\n🧪 TESTING WHALE FOLLOWING TRADING SYSTEM")
    logger.info("="*60)
    
    tests = [
        ("Whale Tracking", test_whale_tracking),
        ("Signal Generation", test_signal_generation),
        ("Paper Trading", test_paper_trading),
        ("Position Management", test_position_management)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            logger.error(f"❌ {test_name} failed: {e}")
            results.append((test_name, False))
    
    # Summary
    logger.info("\n" + "="*60)
    logger.info("TEST SUMMARY")
    logger.info("="*60)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        logger.info(f"{status} - {test_name}")
    
    passed = sum(1 for _, r in results if r)
    logger.info(f"\n{passed}/{len(tests)} tests passed")
    
    if passed == len(tests):
        logger.info("\n🎉 All tests passed! System is ready for paper trading.")
        logger.info("\nTo enable trading:")
        logger.info("  curl -X POST http://localhost:8000/api/trading/enable")
    else:
        logger.error("\n⚠️  Some tests failed. Please fix before enabling trading.")
        sys.exit(1)

if __name__ == "__main__":
    run_all_tests()
```

---

## Implementation Checklist

### Step 1: Database Setup
```bash
# 1. Add new models to backend/models.py (copy code from Phase 1)
# 2. Initialize database
cd backend
python init_trading.py
```

### Step 2: Core Services
```bash
# 3. Create whale_tracker.py (Phase 2)
# 4. Create signal_generator.py (Phase 3)
# 5. Create paper_trader.py (Phase 4)
```

### Step 3: Background Jobs
```bash
# 6. Update scheduler.py with new jobs (Phase 5)
```

### Step 4: API Layer
```bash
# 7. Add API endpoints to app.py (Phase 6)
```

### Step 5: Testing
```bash
# 8. Run initialization
python init_trading.py

# 9. Run tests
python test_trading.py

# 10. Start the system
python scheduler.py &
python app.py
```

### Step 6: Enable Trading
```bash
# 11. Enable automated trading via API
curl -X POST http://localhost:8000/api/trading/enable

# 12. Monitor via dashboard (build frontend in Phase 9)
```

---

## Expected Results After 1 Week

With $100,000 paper trading capital, you should see:

### Realistic Expectations
- **Total Signals Generated**: 20-40 signals
- **Signals Executed**: 10-20 positions (50% execution rate)
- **Win Rate**: 55-65% (following good whales)
- **Average Position Size**: $1,500-2,000
- **Total P&L**: -5% to +10% (highly variable in week 1)
- **Open Positions**: 3-5 at any time
- **Max Drawdown**: 5-10%

### Success Metrics
✅ System runs without errors  
✅ Whale profiles update correctly  
✅ Signals generated for high-confidence whales  
✅ Positions execute at reasonable prices  
✅ Stop-losses trigger when needed  
✅ Take-profits capture gains  

### Warning Signs
🚨 Win rate <45% after 20+ trades  
🚨 Max drawdown >15%  
🚨 No signals generated for 24+ hours  
🚨 Execution errors or API failures  

---

## Next Steps

After 1 week of paper trading:

1. **Review Performance**
   - Analyze which whales were most profitable to follow
   - Check if stop-losses/take-profits are optimal
   - Review signal quality vs execution rate

2. **Tune Parameters**
   - Adjust `min_whale_win_rate` (try 0.70 for higher quality)
   - Modify `take_profit_pct` based on results
   - Change `follow_size_ratio` if positions too small/large

3. **Scale Gradually**
   - If profitable: increase to $250k paper capital
   - If break-even: tune parameters and test 1 more week
   - If losing: pause and analyze what went wrong

4. **Real Money (Optional)**
   - Start with $500-1000 max
   - Set `paper_trading=False` in config
   - Connect real Polymarket API
   - Monitor VERY closely for first 48 hours

---

## Important Notes

⚠️ **This is a test system** - Paper trading != real results  
⚠️ **No guarantees** - Past performance ≠ future results  
⚠️ **Start small** - If going live, start with <1% of capital  
⚠️ **Monitor closely** - Check daily for first 2 weeks  
⚠️ **Have kill switch** - Be ready to disable at any time  

---

Good luck! 🐋💰
