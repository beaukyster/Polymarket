"""
Background scheduler for periodic data refresh from Polymarket API
"""
import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Dict

from database import SessionLocal
from models import Market, Bet, AggregatedMetric, WhaleActivity
from polymarket_client import PolymarketClient
from utils import parse_polymarket_timestamp, is_whale_bet

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataRefreshScheduler:
    """Manages periodic data refresh from Polymarket"""

    def __init__(self):
        self.client = PolymarketClient()
        self.scheduler = BackgroundScheduler()

    def start(self):
        """Start the background scheduler"""
        # Fetch markets every 10 minutes
        self.scheduler.add_job(
            func=self.refresh_markets,
            trigger=IntervalTrigger(minutes=10),
            id='refresh_markets',
            name='Refresh markets from Polymarket',
            replace_existing=True
        )

        # Calculate aggregated metrics every 5 minutes
        self.scheduler.add_job(
            func=self.calculate_metrics,
            trigger=IntervalTrigger(minutes=5),
            id='calculate_metrics',
            name='Calculate aggregated metrics',
            replace_existing=True
        )

        # Calculate whale activity every 15 minutes
        self.scheduler.add_job(
            func=self.calculate_whale_activity,
            trigger=IntervalTrigger(minutes=15),
            id='calculate_whale_activity',
            name='Calculate whale activity',
            replace_existing=True
        )

        # Update whale profiles every 15 minutes
        self.scheduler.add_job(
            func=self.update_whale_profiles,
            trigger=IntervalTrigger(minutes=15),
            id='update_whale_profiles',
            name='Update whale profiles',
            replace_existing=True
        )

        # Generate trading signals every 5 minutes
        self.scheduler.add_job(
            func=self.generate_trading_signals,
            trigger=IntervalTrigger(minutes=5),
            id='generate_trading_signals',
            name='Generate trading signals',
            replace_existing=True
        )

        # Update paper positions every 2 minutes
        self.scheduler.add_job(
            func=self.update_paper_positions,
            trigger=IntervalTrigger(minutes=2),
            id='update_paper_positions',
            name='Update paper positions',
            replace_existing=True
        )

        # Auto-execute signals every 10 minutes
        self.scheduler.add_job(
            func=self.auto_execute_signals,
            trigger=IntervalTrigger(minutes=10),
            id='auto_execute_signals',
            name='Auto-execute signals',
            replace_existing=True
        )

        self.scheduler.start()
        logger.info("Background scheduler started")

        # Run initial refresh
        self.refresh_markets()
        self.calculate_metrics()

    def stop(self):
        """Stop the background scheduler"""
        self.scheduler.shutdown()
        logger.info("Background scheduler stopped")

    def refresh_markets(self):
        """Fetch and update markets from Polymarket API"""
        logger.info("Starting market refresh...")
        db = SessionLocal()

        try:
            # Fetch active markets
            markets_data = self.client.get_markets(limit=200, active=True)

            for market_data in markets_data:
                self._process_market(db, market_data)

            db.commit()
            logger.info(f"Refreshed {len(markets_data)} markets")

        except Exception as e:
            logger.error(f"Error refreshing markets: {e}")
            db.rollback()
        finally:
            db.close()

    def _process_market(self, db: Session, market_data: Dict):
        """Process and store a single market"""
        try:
            import json

            # Get condition ID - this is the primary key
            condition_id = market_data.get('conditionId')
            if not condition_id:
                return

            # Parse outcomes and prices
            outcomes = market_data.get('outcomes', '[]')
            if isinstance(outcomes, str):
                try:
                    outcomes = json.loads(outcomes)
                except json.JSONDecodeError:
                    outcomes = []

            prices_str = market_data.get('outcomePrices', '[0, 0]')
            if isinstance(prices_str, str):
                try:
                    prices = json.loads(prices_str)
                    prices = [float(p) if p else 0.0 for p in prices]
                except (json.JSONDecodeError, ValueError):
                    prices = [0.0, 0.0]
            elif isinstance(prices_str, list):
                prices = [float(p) if p else 0.0 for p in prices_str]
            else:
                prices = [0.0, 0.0]

            # Calculate current odds (YES price)
            current_odds = prices[0] if len(prices) > 0 else 0.0

            # Parse end date
            end_date = None
            if market_data.get('endDate'):
                try:
                    end_date = datetime.fromisoformat(market_data.get('endDate').replace('Z', '+00:00'))
                except:
                    pass

            # Check if market exists
            market = db.query(Market).filter(Market.id == condition_id).first()

            if not market:
                market = Market(
                    id=condition_id,
                    question=market_data.get('question', '')[:500],
                    end_date=end_date,
                    category=market_data.get('category', 'Other'),
                    total_volume=float(market_data.get('volume', 0)),
                    active=1 if market_data.get('active', False) else 0,
                    yes_price=current_odds,
                    no_price=prices[1] if len(prices) > 1 else (1.0 - current_odds),
                    condition_id=condition_id,
                    market_slug=market_data.get('slug', ''),
                    current_odds=current_odds,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                db.add(market)
            else:
                # Update existing market
                market.question = market_data.get('question', '')[:500]
                market.end_date = end_date
                market.category = market_data.get('category', 'Other')
                market.total_volume = float(market_data.get('volume', 0))
                market.active = 1 if market_data.get('active', False) else 0
                market.yes_price = current_odds
                market.no_price = prices[1] if len(prices) > 1 else (1.0 - current_odds)
                market.condition_id = condition_id
                market.market_slug = market_data.get('slug', '')
                market.current_odds = current_odds
                market.updated_at = datetime.utcnow()

        except Exception as e:
            logger.error(f"Error processing market {market_data.get('question', 'unknown')}: {e}")

    def _process_trades(self, db: Session, market_id: str):
        """Process trades for a market (placeholder for actual implementation)"""
        # In a real implementation, you would:
        # 1. Fetch recent trades from Polymarket API
        # 2. Parse trade data
        # 3. Store in Bet table
        # 4. Update market volume
        pass

    def calculate_metrics(self):
        """Calculate aggregated metrics for all markets"""
        logger.info("Starting metrics calculation...")
        db = SessionLocal()

        try:
            periods = ['1h', '6h', '24h', '7d', '30d']
            markets = db.query(Market).filter(Market.active == 1).all()

            for market in markets:
                for period in periods:
                    self._calculate_market_metrics(db, market, period)

            db.commit()
            logger.info(f"Calculated metrics for {len(markets)} markets")

        except Exception as e:
            logger.error(f"Error calculating metrics: {e}")
            db.rollback()
        finally:
            db.close()

    def _calculate_market_metrics(self, db: Session, market: Market, period: str):
        """Calculate metrics for a single market and period"""
        try:
            # Get timestamp for period start
            from utils import get_timestamp_for_period
            start_time = get_timestamp_for_period(period)

            # Query bets in this period
            bets = db.query(Bet).filter(
                Bet.market_id == market.id,
                Bet.timestamp >= start_time
            ).all()

            if not bets:
                return

            # Calculate metrics
            total_volume = sum(bet.bet_size_usd for bet in bets)
            bet_count = len(bets)
            largest_bet = max(bet.bet_size_usd for bet in bets)
            whale_count = sum(1 for bet in bets if is_whale_bet(bet.bet_size_usd))

            # Update or create metric
            metric = db.query(AggregatedMetric).filter(
                AggregatedMetric.market_id == market.id,
                AggregatedMetric.period == period
            ).first()

            if not metric:
                metric = AggregatedMetric(market_id=market.id, period=period)

            metric.total_volume = total_volume
            metric.bet_count = bet_count
            metric.largest_bet = largest_bet
            metric.whale_count = whale_count
            metric.calculated_at = datetime.utcnow()

            db.merge(metric)

        except Exception as e:
            logger.error(f"Error calculating metrics for market {market.id}, period {period}: {e}")

    def calculate_whale_activity(self):
        """Calculate whale activity statistics"""
        logger.info("Starting whale activity calculation...")
        db = SessionLocal()

        try:
            periods = ['7d', '30d']

            for period in periods:
                from utils import get_timestamp_for_period
                start_time = get_timestamp_for_period(period)

                # Get all traders with significant activity
                traders = db.query(Bet.trader_address).filter(
                    Bet.trader_address.isnot(None),
                    Bet.timestamp >= start_time
                ).distinct().all()

                for (trader_address,) in traders:
                    if not trader_address:
                        continue

                    # Get trader's bets
                    bets = db.query(Bet).filter(
                        Bet.trader_address == trader_address,
                        Bet.timestamp >= start_time
                    ).all()

                    total_volume = sum(bet.bet_size_usd for bet in bets)

                    # Only track if total volume > $50k (whale threshold)
                    if total_volume < 50000:
                        continue

                    # Calculate statistics
                    bet_count = len(bets)
                    markets_count = len(set(bet.market_id for bet in bets))
                    largest_bet = max(bet.bet_size_usd for bet in bets)
                    last_activity = max(bet.timestamp for bet in bets)

                    # Update or create whale activity record
                    whale = db.query(WhaleActivity).filter(
                        WhaleActivity.trader_address == trader_address,
                        WhaleActivity.period == period
                    ).first()

                    if not whale:
                        whale = WhaleActivity(trader_address=trader_address, period=period)

                    whale.total_volume = total_volume
                    whale.bet_count = bet_count
                    whale.markets_count = markets_count
                    whale.largest_bet = largest_bet
                    whale.last_activity = last_activity
                    whale.calculated_at = datetime.utcnow()

                    db.merge(whale)

            db.commit()
            logger.info("Whale activity calculation completed")

        except Exception as e:
            logger.error(f"Error calculating whale activity: {e}")
            db.rollback()
        finally:
            db.close()

    def update_whale_profiles(self):
        """Update whale profiles every 15 minutes"""
        logger.info("Starting whale profile update...")
        db = SessionLocal()
        try:
            from whale_tracker import WhaleTracker
            tracker = WhaleTracker(db)
            tracker.update_all_whale_profiles()
            logger.info("✅ Whale profiles updated")
        except Exception as e:
            logger.error(f"Error updating whale profiles: {e}")
        finally:
            db.close()

    def generate_trading_signals(self):
        """Generate new trading signals every 5 minutes"""
        logger.info("Generating trading signals...")
        db = SessionLocal()
        try:
            from signal_generator import SignalGenerator
            generator = SignalGenerator(db)
            signals = generator.generate_whale_follow_signals()
            generator.expire_old_signals()
            logger.info(f"✅ Generated {len(signals)} signals")
        except Exception as e:
            logger.error(f"Error generating signals: {e}")
        finally:
            db.close()

    def update_paper_positions(self):
        """Update paper trading positions every 2 minutes"""
        logger.info("Updating paper positions...")
        db = SessionLocal()
        try:
            from paper_trader import PaperTrader
            trader = PaperTrader(db)
            trader.update_open_positions()
            trader.check_exit_conditions()
            logger.info("✅ Paper positions updated")
        except Exception as e:
            logger.error(f"Error updating positions: {e}")
        finally:
            db.close()

    def auto_execute_signals(self):
        """Auto-execute high-confidence signals every 10 minutes"""
        logger.info("Auto-executing signals...")
        db = SessionLocal()
        try:
            from models import TradingConfig
            from paper_trader import PaperTrader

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


# Global scheduler instance
scheduler_instance = DataRefreshScheduler()
