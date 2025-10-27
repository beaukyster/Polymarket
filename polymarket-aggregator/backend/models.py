"""
Database models for Polymarket aggregator
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Index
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
