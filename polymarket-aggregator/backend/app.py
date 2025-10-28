"""
FastAPI application for Polymarket bet aggregator
"""
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from typing import List, Optional
from datetime import datetime
import os

from database import get_db, init_db
from models import Market, Bet, AggregatedMetric, WhaleActivity
from scheduler import scheduler_instance
from utils import (
    format_usd, format_time_ago, get_timestamp_for_period,
    truncate_text, calculate_percentage_change
)

# Initialize FastAPI app
app = FastAPI(
    title="Polymarket Bet Aggregator API",
    description="Real-time betting activity tracker for Polymarket",
    version="1.0.0"
)

# CORS configuration
CORS_ORIGINS = os.getenv('CORS_ORIGINS', 'http://localhost:3000,http://localhost:5173').split(',')

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize database and start scheduler on startup"""
    init_db()
    scheduler_instance.start()
    print("✓ API server started")


@app.on_event("shutdown")
async def shutdown_event():
    """Stop scheduler on shutdown"""
    scheduler_instance.stop()
    print("✓ API server stopped")


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


# Market endpoints
@app.get("/api/markets")
async def get_markets(
    category: Optional[str] = None,
    active: Optional[bool] = True,
    min_volume: Optional[float] = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    sort_by: str = Query("volume", regex="^(volume|created_at|end_date)$"),
    db: Session = Depends(get_db)
):
    """
    Get markets with optional filters

    Args:
        category: Filter by category
        active: Filter by active status
        min_volume: Minimum volume threshold
        limit: Number of results
        offset: Pagination offset
        sort_by: Sort field (volume, created_at, end_date)
    """
    query = db.query(Market)

    # Apply filters
    if category:
        query = query.filter(Market.category == category)
    if active is not None:
        query = query.filter(Market.active == (1 if active else 0))
    if min_volume:
        query = query.filter(Market.total_volume >= min_volume)

    # Apply sorting
    if sort_by == "volume":
        query = query.order_by(desc(Market.total_volume))
    elif sort_by == "created_at":
        query = query.order_by(desc(Market.created_at))
    elif sort_by == "end_date":
        query = query.order_by(desc(Market.end_date))

    # Get total count
    total = query.count()

    # Apply pagination
    markets = query.limit(limit).offset(offset).all()

    # Format response
    results = []
    for market in markets:
        results.append({
            "id": market.id,
            "question": market.question,
            "category": market.category,
            "total_volume": market.total_volume,
            "volume_formatted": format_usd(market.total_volume),
            "yes_price": market.yes_price,
            "no_price": market.no_price,
            "end_date": market.end_date.isoformat() if market.end_date else None,
            "active": bool(market.active),
            "market_slug": market.market_slug,
            "polymarket_url": f"https://polymarket.com/event/{market.market_slug}" if market.market_slug else None
        })

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "results": results
    }


@app.get("/api/markets/high-volume")
async def get_high_volume_markets(
    period: str = Query("24h", regex="^(1h|6h|24h|7d|30d)$"),
    min_volume: float = Query(10000.0, ge=0),
    category: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """
    Get high volume markets

    Args:
        period: Time period for volume calculation
        min_volume: Minimum volume threshold
        category: Filter by category
        limit: Number of results
    """
    # Get metrics for the specified period
    query = db.query(AggregatedMetric).join(Market).filter(
        AggregatedMetric.period == period,
        AggregatedMetric.total_volume >= min_volume,
        Market.active == 1
    )

    if category:
        query = query.filter(Market.category == category)

    metrics = query.order_by(desc(AggregatedMetric.total_volume)).limit(limit).all()

    # Format response with volume change calculation
    results = []
    for metric in metrics:
        # Get previous period for % change calculation
        # For simplicity, we'll skip this for now but you could implement it
        volume_change = None

        results.append({
            "market_id": metric.market_id,
            "question": metric.market.question,
            "category": metric.market.category,
            "volume": metric.total_volume,
            "volume_formatted": format_usd(metric.total_volume),
            "volume_change_percent": volume_change,
            "bet_count": metric.bet_count,
            "largest_bet": metric.largest_bet,
            "whale_count": metric.whale_count,
            "yes_price": metric.market.yes_price,
            "no_price": metric.market.no_price,
            "polymarket_url": f"https://polymarket.com/event/{metric.market.market_slug}" if metric.market.market_slug else None
        })

    return {
        "period": period,
        "min_volume": min_volume,
        "total": len(results),
        "results": results
    }


@app.get("/api/markets/{market_id}")
async def get_market(market_id: str, db: Session = Depends(get_db)):
    """
    Get single market details with recent bets and metrics

    Args:
        market_id: Market ID
    """
    market = db.query(Market).filter(Market.id == market_id).first()

    if not market:
        raise HTTPException(status_code=404, detail="Market not found")

    # Get recent bets
    recent_bets = db.query(Bet).filter(
        Bet.market_id == market_id
    ).order_by(desc(Bet.timestamp)).limit(50).all()

    # Get metrics for different periods
    metrics = {}
    for period in ['1h', '6h', '24h', '7d']:
        metric = db.query(AggregatedMetric).filter(
            AggregatedMetric.market_id == market_id,
            AggregatedMetric.period == period
        ).first()

        if metric:
            metrics[period] = {
                "total_volume": metric.total_volume,
                "bet_count": metric.bet_count,
                "largest_bet": metric.largest_bet,
                "whale_count": metric.whale_count
            }

    # Format response
    return {
        "id": market.id,
        "question": market.question,
        "category": market.category,
        "total_volume": market.total_volume,
        "yes_price": market.yes_price,
        "no_price": market.no_price,
        "end_date": market.end_date.isoformat() if market.end_date else None,
        "active": bool(market.active),
        "market_slug": market.market_slug,
        "polymarket_url": f"https://polymarket.com/event/{market.market_slug}" if market.market_slug else None,
        "metrics": metrics,
        "recent_bets": [
            {
                "id": bet.id,
                "bet_size_usd": bet.bet_size_usd,
                "bet_size_formatted": format_usd(bet.bet_size_usd),
                "outcome": bet.outcome,
                "timestamp": bet.timestamp.isoformat(),
                "time_ago": format_time_ago(bet.timestamp),
                "trader_address": bet.trader_address,
                "price": bet.price
            }
            for bet in recent_bets
        ]
    }


@app.get("/api/bets/largest")
async def get_largest_bets(
    period: str = Query("24h", regex="^(1h|6h|24h|7d|30d)$"),
    min_size: float = Query(1000.0, ge=0),
    outcome: Optional[str] = Query(None, regex="^(YES|NO)$"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """
    Get largest recent bets

    Args:
        period: Time period (1h, 6h, 24h, 7d, 30d)
        min_size: Minimum bet size in USD
        outcome: Filter by outcome (YES/NO)
        limit: Number of results
    """
    start_time = get_timestamp_for_period(period)

    query = db.query(Bet).join(Market).filter(
        Bet.timestamp >= start_time,
        Bet.bet_size_usd >= min_size
    )

    if outcome:
        query = query.filter(Bet.outcome == outcome.upper())

    bets = query.order_by(desc(Bet.bet_size_usd)).limit(limit).all()

    # Format response
    results = []
    for bet in bets:
        results.append({
            "id": bet.id,
            "market_id": bet.market_id,
            "market_question": truncate_text(bet.market.question, 100),
            "market_question_full": bet.market.question,
            "bet_size_usd": bet.bet_size_usd,
            "bet_size_formatted": format_usd(bet.bet_size_usd),
            "outcome": bet.outcome,
            "timestamp": bet.timestamp.isoformat(),
            "time_ago": format_time_ago(bet.timestamp),
            "trader_address": bet.trader_address,
            "price": bet.price,
            "polymarket_url": f"https://polymarket.com/event/{bet.market.market_slug}" if bet.market.market_slug else None
        })

    return {
        "period": period,
        "min_size": min_size,
        "total": len(results),
        "results": results
    }


@app.get("/api/whales")
async def get_whale_activity(
    period: str = Query("7d", regex="^(7d|30d)$"),
    min_volume: float = Query(50000.0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """
    Get whale (large trader) activity

    Args:
        period: Time period (7d or 30d)
        min_volume: Minimum total volume threshold
        limit: Number of results
    """
    whales = db.query(WhaleActivity).filter(
        WhaleActivity.period == period,
        WhaleActivity.total_volume >= min_volume
    ).order_by(desc(WhaleActivity.total_volume)).limit(limit).all()

    # Format response
    results = []
    for whale in whales:
        # Calculate win rate if data available
        win_rate = None
        if whale.wins + whale.losses > 0:
            win_rate = (whale.wins / (whale.wins + whale.losses)) * 100

        results.append({
            "trader_address": whale.trader_address,
            "trader_address_short": f"{whale.trader_address[:6]}...{whale.trader_address[-4:]}" if whale.trader_address else None,
            "total_volume": whale.total_volume,
            "volume_formatted": format_usd(whale.total_volume),
            "bet_count": whale.bet_count,
            "markets_count": whale.markets_count,
            "largest_bet": whale.largest_bet,
            "largest_bet_formatted": format_usd(whale.largest_bet),
            "win_rate": win_rate,
            "last_activity": whale.last_activity.isoformat() if whale.last_activity else None,
            "last_activity_ago": format_time_ago(whale.last_activity) if whale.last_activity else None
        })

    return {
        "period": period,
        "min_volume": min_volume,
        "total": len(results),
        "results": results
    }


@app.get("/api/categories")
async def get_categories(db: Session = Depends(get_db)):
    """Get list of market categories with counts"""
    categories = db.query(
        Market.category,
        func.count(Market.id).label('count'),
        func.sum(Market.total_volume).label('total_volume')
    ).filter(
        Market.active == 1
    ).group_by(Market.category).all()

    results = [
        {
            "category": cat,
            "market_count": count,
            "total_volume": vol or 0,
            "volume_formatted": format_usd(vol or 0)
        }
        for cat, count, vol in categories
    ]

    return {"categories": results}


# ============================================================================
# WHALE FOLLOWING TRADING ENDPOINTS
# ============================================================================

@app.get("/api/whales/top")
async def get_top_whales(
    tier: Optional[str] = None,
    min_win_rate: float = 0.60,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Get top performing whale traders"""
    from whale_tracker import WhaleTracker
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


@app.get("/api/signals/active")
async def get_active_signals(
    min_confidence: float = 0.0,
    db: Session = Depends(get_db)
):
    """Get active trading signals"""
    from signal_generator import SignalGenerator
    generator = SignalGenerator(db)
    signals = generator.get_active_signals(min_confidence=min_confidence)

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
                "reasoning": s.reasoning,
                "status": s.status,
                "created_at": s.created_at.isoformat(),
                "expires_at": s.expires_at.isoformat() if s.expires_at else None
            }
            for s in signals
        ],
        "count": len(signals)
    }


@app.get("/api/signals/{signal_id}")
async def get_signal(signal_id: int, db: Session = Depends(get_db)):
    """Get a specific signal by ID"""
    from models import TradingSignal
    signal = db.query(TradingSignal).filter(TradingSignal.id == signal_id).first()

    if not signal:
        raise HTTPException(status_code=404, detail="Signal not found")

    return {
        "id": signal.id,
        "market_id": signal.market_id,
        "whale_address": signal.whale_address,
        "signal_type": signal.signal_type,
        "recommended_side": signal.recommended_side,
        "recommended_size": signal.recommended_size,
        "confidence": signal.confidence,
        "whale_bet_size": signal.whale_bet_size,
        "whale_win_rate": signal.whale_win_rate,
        "target_entry_price": signal.target_entry_price,
        "reasoning": signal.reasoning,
        "status": signal.status,
        "created_at": signal.created_at.isoformat(),
        "expires_at": signal.expires_at.isoformat() if signal.expires_at else None
    }


@app.get("/api/paper/portfolio")
async def get_paper_portfolio(db: Session = Depends(get_db)):
    """Get paper trading portfolio summary"""
    from models import PaperPortfolio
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
        "max_drawdown_pct": portfolio.max_drawdown_pct,
        "started_at": portfolio.started_at.isoformat()
    }


@app.get("/api/paper/positions")
async def get_paper_positions(
    status: str = "OPEN",
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get paper trading positions"""
    from models import PaperPosition
    query = db.query(PaperPosition).filter(PaperPosition.status == status)
    positions = query.order_by(PaperPosition.entry_time.desc()).limit(limit).all()

    return {
        "positions": [
            {
                "id": p.id,
                "market_id": p.market_id,
                "side": p.side,
                "entry_price": p.entry_price,
                "current_price": p.current_price,
                "size": p.size,
                "unrealized_pnl": p.unrealized_pnl,
                "unrealized_pnl_pct": p.unrealized_pnl_pct,
                "realized_pnl": p.realized_pnl,
                "realized_pnl_pct": p.realized_pnl_pct,
                "status": p.status,
                "entry_time": p.entry_time.isoformat(),
                "exit_time": p.exit_time.isoformat() if p.exit_time else None
            }
            for p in positions
        ],
        "count": len(positions)
    }


@app.get("/api/trading/config")
async def get_trading_config(db: Session = Depends(get_db)):
    """Get trading configuration"""
    from models import TradingConfig
    config = db.query(TradingConfig).first()

    if not config:
        raise HTTPException(status_code=404, detail="Config not found")

    return {
        "enabled": config.enabled,
        "paper_trading": config.paper_trading,
        "max_position_size": config.max_position_size,
        "max_positions": config.max_positions,
        "min_whale_bet_size": config.min_whale_bet_size,
        "min_whale_win_rate": config.min_whale_win_rate,
        "min_signal_confidence": config.min_signal_confidence,
        "take_profit_pct": config.take_profit_pct,
        "stop_loss_pct": config.stop_loss_pct,
        "whale_follow_enabled": config.whale_follow_enabled
    }


@app.post("/api/trading/enable")
async def enable_trading(db: Session = Depends(get_db)):
    """Enable automated trading"""
    from models import TradingConfig
    config = db.query(TradingConfig).first()
    config.enabled = True
    db.commit()
    return {"message": "Trading enabled", "enabled": True}


@app.post("/api/trading/disable")
async def disable_trading(db: Session = Depends(get_db)):
    """Disable automated trading (KILL SWITCH)"""
    from models import TradingConfig
    config = db.query(TradingConfig).first()
    config.enabled = False
    db.commit()
    return {"message": "Trading disabled (kill switch activated)", "enabled": False}


@app.post("/api/paper/execute/{signal_id}")
async def execute_paper_trade(
    signal_id: int,
    db: Session = Depends(get_db)
):
    """Manually execute a paper trade from a signal"""
    from models import TradingSignal
    from paper_trader import PaperTrader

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
            "position_id": position.id,
            "size": position.size,
            "entry_price": position.entry_price
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/stats/performance")
async def get_performance_stats(
    days: int = 7,
    db: Session = Depends(get_db)
):
    """Get performance statistics"""
    from models import PaperPosition
    from datetime import timedelta

    cutoff = datetime.utcnow() - timedelta(days=days)

    positions = db.query(PaperPosition).filter(
        PaperPosition.status == "CLOSED",
        PaperPosition.exit_time >= cutoff
    ).all()

    if not positions:
        return {
            "days": days,
            "total_trades": 0,
            "win_rate": 0,
            "total_pnl": 0
        }

    winning = [p for p in positions if p.realized_pnl and p.realized_pnl > 0]
    total_pnl = sum(p.realized_pnl for p in positions if p.realized_pnl)

    return {
        "days": days,
        "total_trades": len(positions),
        "winning_trades": len(winning),
        "win_rate": (len(winning) / len(positions) * 100) if positions else 0,
        "total_pnl": total_pnl
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=True)
