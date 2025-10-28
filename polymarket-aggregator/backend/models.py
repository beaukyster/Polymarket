"""
Database models for Polymarket aggregator
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Index, Boolean, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Market(Base):
    """Represents a Polymarket prediction market"""
    __tablename__ = 'markets'

    id = Column(String, primary_key=True)
    question = Column(String, nullable=False)
    category = Column(String, nullable=True)
    end_date = Column(DateTime, nullable=True)
    total_volume = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Market status and current prices
    active = Column(Integer, default=1)  # Boolean: 1 for active, 0 for closed
    yes_price = Column(Float, nullable=True)  # Current YES token price (0-1)
    no_price = Column(Float, nullable=True)   # Current NO token price (0-1)

    # Additional metadata
    condition_id = Column(String, nullable=True)
    market_slug = Column(String, nullable=True)

    # Resolution tracking
    resolved = Column(Boolean, default=False)
    winning_outcome = Column(String, nullable=True)  # 'YES' or 'NO'
    current_odds = Column(Float, nullable=True)  # Current market odds for YES

    # Relationships
    bets = relationship("Bet", back_populates="market", cascade="all, delete-orphan")
    metrics = relationship("AggregatedMetric", back_populates="market", cascade="all, delete-orphan")

    # Indexes for performance
    __table_args__ = (
        Index('idx_markets_category', 'category'),
        Index('idx_markets_end_date', 'end_date'),
        Index('idx_markets_volume', 'total_volume'),
        Index('idx_markets_active', 'active'),
    )


class Bet(Base):
    """Represents individual bets/trades on markets"""
    __tablename__ = 'bets'

    id = Column(Integer, primary_key=True, autoincrement=True)
    market_id = Column(String, ForeignKey('markets.id'), nullable=False)
    bet_size_usd = Column(Float, nullable=False)
    outcome = Column(String, nullable=False)  # 'YES' or 'NO'
    timestamp = Column(DateTime, nullable=False)
    transaction_hash = Column(String, nullable=True, unique=True)

    # Trader information (if available)
    trader_address = Column(String, nullable=True)

    # Price at time of bet
    price = Column(Float, nullable=True)

    # Relationships
    market = relationship("Market", back_populates="bets")

    # Indexes for performance
    __table_args__ = (
        Index('idx_bets_market_id', 'market_id'),
        Index('idx_bets_timestamp', 'timestamp'),
        Index('idx_bets_size', 'bet_size_usd'),
        Index('idx_bets_trader', 'trader_address'),
        Index('idx_bets_market_timestamp', 'market_id', 'timestamp'),
    )


class AggregatedMetric(Base):
    """Pre-calculated metrics for markets over different time periods"""
    __tablename__ = 'aggregated_metrics'

    id = Column(Integer, primary_key=True, autoincrement=True)
    market_id = Column(String, ForeignKey('markets.id'), nullable=False)
    period = Column(String, nullable=False)  # '1h', '6h', '24h', '7d', '30d'

    largest_bet = Column(Float, default=0.0)
    total_volume = Column(Float, default=0.0)
    bet_count = Column(Integer, default=0)
    whale_count = Column(Integer, default=0)  # Bets > $10k

    calculated_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    market = relationship("Market", back_populates="metrics")

    # Indexes
    __table_args__ = (
        Index('idx_metrics_market_period', 'market_id', 'period', unique=True),
        Index('idx_metrics_volume', 'total_volume'),
        Index('idx_metrics_calculated', 'calculated_at'),
    )


class WhaleActivity(Base):
    """Tracks whale (large trader) activity"""
    __tablename__ = 'whale_activity'

    id = Column(Integer, primary_key=True, autoincrement=True)
    trader_address = Column(String, nullable=False)
    period = Column(String, nullable=False)  # '7d', '30d'

    total_volume = Column(Float, default=0.0)
    bet_count = Column(Integer, default=0)
    markets_count = Column(Integer, default=0)
    largest_bet = Column(Float, default=0.0)

    # Win rate (if we can calculate from resolved markets)
    wins = Column(Integer, default=0)
    losses = Column(Integer, default=0)

    last_activity = Column(DateTime, nullable=True)
    calculated_at = Column(DateTime, default=datetime.utcnow)

    # Indexes
    __table_args__ = (
        Index('idx_whale_address_period', 'trader_address', 'period', unique=True),
        Index('idx_whale_volume', 'total_volume'),
        Index('idx_whale_last_activity', 'last_activity'),
    )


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
    from database import engine, get_db
    Base.metadata.create_all(bind=engine)

    # Create default config if doesn't exist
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
