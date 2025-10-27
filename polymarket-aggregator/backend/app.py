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


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=True)
