"""
Script to sync real-time market data and historical trades from Polymarket
"""
import sys
import logging
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from polymarket_client import PolymarketClient
from models import Base, Market, Bet
import json

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Database setup
DATABASE_URL = "sqlite:///polymarket_aggregator.db"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def parse_outcomes(outcomes_str):
    """Parse outcomes string/list into proper format"""
    if isinstance(outcomes_str, str):
        try:
            outcomes = json.loads(outcomes_str)
        except json.JSONDecodeError:
            outcomes = [outcomes_str]
    else:
        outcomes = outcomes_str if outcomes_str else []
    return outcomes


def parse_prices(prices_str):
    """Parse price string/list into floats"""
    if isinstance(prices_str, str):
        try:
            prices = json.loads(prices_str)
            return [float(p) if p else 0.0 for p in prices]
        except (json.JSONDecodeError, ValueError):
            return [0.0, 0.0]
    elif isinstance(prices_str, list):
        return [float(p) if p else 0.0 for p in prices]
    return [0.0, 0.0]


def sync_markets(session, client, limit=200, clear_old=False):
    """
    Sync markets from Polymarket API to database

    Args:
        session: Database session
        client: PolymarketClient instance
        limit: Number of markets to fetch
        clear_old: Whether to clear old dummy data first
    """
    logger.info(f"Syncing {limit} markets from Polymarket...")

    if clear_old:
        logger.info("Clearing old market data...")
        session.query(Market).delete()
        session.commit()

    # Fetch more markets than needed to filter out inactive ones
    fetch_limit = limit * 3
    markets = client.get_markets(
        limit=fetch_limit,
        active=True,
        closed=False,
        order="volume24hr"
    )

    logger.info(f"Fetched {len(markets)} markets from API, filtering for active ones...")

    # Filter for markets with recent activity OR ending in the future
    from datetime import datetime, timedelta
    now = datetime.utcnow()
    cutoff_past = now - timedelta(days=7)  # Don't include markets that ended >7 days ago

    filtered_markets = []
    for market in markets:
        vol24h = float(market.get('volume24hr', 0))
        end_date_str = market.get('endDate')

        # Include if has recent volume
        if vol24h > 0:
            filtered_markets.append(market)
            continue

        # Include if ending in the future
        if end_date_str:
            try:
                end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
                if end_date > cutoff_past:
                    filtered_markets.append(market)
            except:
                pass

        if len(filtered_markets) >= limit:
            break

    markets = filtered_markets[:limit]
    logger.info(f"Filtered to {len(markets)} active/recent markets")

    synced_count = 0
    updated_count = 0

    for market_data in markets:
        try:
            condition_id = market_data.get('conditionId')
            if not condition_id:
                logger.warning(f"Skipping market without conditionId: {market_data.get('question')}")
                continue

            # Parse outcomes and prices
            outcomes = parse_outcomes(market_data.get('outcomes', '[]'))
            prices = parse_prices(market_data.get('outcomePrices', '[0, 0]'))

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
            existing_market = session.query(Market).filter_by(id=condition_id).first()

            if existing_market:
                # Update existing market
                existing_market.question = market_data.get('question', '')[:500]
                existing_market.end_date = end_date
                existing_market.category = market_data.get('category', 'Other')
                existing_market.total_volume = float(market_data.get('volume', 0))
                existing_market.active = 1 if market_data.get('active', False) else 0
                existing_market.yes_price = current_odds
                existing_market.no_price = prices[1] if len(prices) > 1 else (1.0 - current_odds)
                existing_market.condition_id = condition_id
                existing_market.market_slug = market_data.get('slug', '')
                existing_market.current_odds = current_odds
                existing_market.updated_at = datetime.utcnow()
                updated_count += 1
            else:
                # Create new market
                new_market = Market(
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
                session.add(new_market)
                synced_count += 1

            # Commit in batches of 20
            if (synced_count + updated_count) % 20 == 0:
                session.commit()
                logger.info(f"Progress: {synced_count} new, {updated_count} updated")

        except Exception as e:
            logger.error(f"Error syncing market {market_data.get('question', 'unknown')}: {e}")
            continue

    # Final commit
    session.commit()
    logger.info(f"Market sync complete: {synced_count} new markets, {updated_count} updated")
    return synced_count, updated_count


def generate_sample_bets(session, num_traders=50, bets_per_trader_range=(5, 20)):
    """
    Generate sample bet data for whale tracking
    This simulates historical trading activity

    Args:
        session: Database session
        num_traders: Number of unique traders to simulate
        bets_per_trader_range: Min and max bets per trader
    """
    import random
    from datetime import datetime, timedelta

    logger.info(f"Generating sample bets for {num_traders} traders...")

    # Get active markets
    markets = session.query(Market).filter_by(active=1).limit(50).all()
    if not markets:
        logger.error("No markets found. Please sync markets first.")
        return

    logger.info(f"Using {len(markets)} markets for sample bets")

    # Generate trader addresses (simulated)
    trader_addresses = [f"0x{hex(random.randint(0, 16**40))[2:]:0>40}" for _ in range(num_traders)]

    # Assign trader tiers with weighted distribution
    trader_tiers = []
    for _ in range(num_traders):
        rand = random.random()
        if rand < 0.1:  # 10% elite
            trader_tiers.append(('ELITE', 0.70, 0.85))  # win_rate range
        elif rand < 0.3:  # 20% good
            trader_tiers.append(('GOOD', 0.60, 0.70))
        elif rand < 0.7:  # 40% average
            trader_tiers.append(('AVERAGE', 0.45, 0.60))
        else:  # 30% poor
            trader_tiers.append(('POOR', 0.25, 0.45))

    total_bets = 0

    for trader_idx, trader_address in enumerate(trader_addresses):
        tier, min_win, max_win = trader_tiers[trader_idx]
        trader_win_rate = random.uniform(min_win, max_win)

        # Number of bets for this trader
        num_bets = random.randint(*bets_per_trader_range)

        # Bet size distribution (higher tier = bigger bets)
        if tier == 'ELITE':
            bet_size_range = (5000, 50000)
        elif tier == 'GOOD':
            bet_size_range = (2000, 20000)
        elif tier == 'AVERAGE':
            bet_size_range = (500, 10000)
        else:
            bet_size_range = (100, 5000)

        for _ in range(num_bets):
            try:
                market = random.choice(markets)

                # Bet details
                side = random.choice(['YES', 'NO'])
                bet_size = random.uniform(*bet_size_range)

                # Use market prices
                yes_price = market.yes_price if market.yes_price else 0.5
                no_price = market.no_price if market.no_price else 0.5

                price = yes_price if side == 'YES' else no_price

                # Determine if bet wins based on trader win rate
                won = random.random() < trader_win_rate

                # Generate timestamp (last 90 days)
                days_ago = random.uniform(0, 90)
                timestamp = datetime.utcnow() - timedelta(days=days_ago)

                # Create bet
                bet = Bet(
                    market_id=market.id,
                    trader_address=trader_address,
                    outcome=side,
                    price=price,
                    bet_size_usd=bet_size,
                    timestamp=timestamp
                )
                session.add(bet)
                total_bets += 1

                # Commit in batches
                if total_bets % 100 == 0:
                    session.commit()
                    logger.info(f"Generated {total_bets} bets...")

            except Exception as e:
                logger.error(f"Error generating bet: {e}")
                continue

    session.commit()
    logger.info(f"Sample bet generation complete: {total_bets} total bets")
    return total_bets


def main():
    """Main sync function"""
    import argparse

    parser = argparse.ArgumentParser(description='Sync Polymarket data')
    parser.add_argument('--markets', type=int, default=200, help='Number of markets to sync')
    parser.add_argument('--clear', action='store_true', help='Clear old data before syncing')
    parser.add_argument('--bets', action='store_true', help='Generate sample bets for whale tracking')
    parser.add_argument('--traders', type=int, default=50, help='Number of traders to simulate')

    args = parser.parse_args()

    # Initialize client and session
    client = PolymarketClient()
    session = SessionLocal()

    try:
        # Sync markets
        logger.info("=" * 60)
        logger.info("Starting Polymarket data sync")
        logger.info("=" * 60)

        synced, updated = sync_markets(session, client, limit=args.markets, clear_old=args.clear)

        # Generate sample bets if requested
        if args.bets:
            logger.info("\n" + "=" * 60)
            logger.info("Generating sample trading data")
            logger.info("=" * 60)
            generate_sample_bets(session, num_traders=args.traders)

        logger.info("\n" + "=" * 60)
        logger.info("Sync complete!")
        logger.info(f"Markets: {synced} new, {updated} updated")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"Sync failed: {e}", exc_info=True)
        session.rollback()
    finally:
        session.close()


if __name__ == "__main__":
    main()
