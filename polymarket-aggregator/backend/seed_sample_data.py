"""
Sample data seeding script for testing the application
Run this to populate the database with sample data if Polymarket API is unavailable
"""
import sys
from datetime import datetime, timedelta
import random
from database import SessionLocal, init_db
from models import Market, Bet, AggregatedMetric, WhaleActivity
from utils import get_timestamp_for_period

# Sample market categories
CATEGORIES = ['Politics', 'Crypto', 'Sports', 'Entertainment', 'Science']

# Sample market questions
SAMPLE_QUESTIONS = [
    "Will Bitcoin reach $100,000 by end of 2024?",
    "Will Donald Trump win the 2024 US Presidential Election?",
    "Will Arsenal win the Premier League 2024?",
    "Will Ethereum merge to Proof of Stake in 2024?",
    "Will SpaceX land humans on Mars by 2030?",
    "Will AI surpass human performance on AGI benchmarks by 2025?",
    "Will Taylor Swift release a new album in 2024?",
    "Will Fed raise interest rates in Q1 2024?",
    "Will Tesla stock reach $300 by end of 2024?",
    "Will India win the Cricket World Cup 2024?",
]

# Sample trader addresses
SAMPLE_ADDRESSES = [
    "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb1",
    "0x1234567890123456789012345678901234567890",
    "0xabcdefabcdefabcdefabcdefabcdefabcdefabcd",
    "0x9876543210987654321098765432109876543210",
    "0xfedcbafedcbafedcbafedcbafedcbafedcbafed",
]


def seed_markets(db, num_markets=20):
    """Create sample markets"""
    print(f"Seeding {num_markets} markets...")

    markets = []
    for i in range(num_markets):
        market_id = f"market_{i:04d}"

        market = Market(
            id=market_id,
            question=random.choice(SAMPLE_QUESTIONS),
            category=random.choice(CATEGORIES),
            end_date=datetime.utcnow() + timedelta(days=random.randint(30, 365)),
            total_volume=random.uniform(10000, 5000000),
            created_at=datetime.utcnow() - timedelta(days=random.randint(1, 90)),
            active=1,
            yes_price=random.uniform(0.3, 0.7),
            no_price=0.0,  # Will be calculated as 1 - yes_price
            market_slug=f"market-{i:04d}-slug",
            condition_id=f"condition_{i:04d}"
        )
        market.no_price = 1 - market.yes_price

        markets.append(market)
        db.add(market)

    db.commit()
    print(f"✓ Created {len(markets)} markets")
    return markets


def seed_bets(db, markets, num_bets=500):
    """Create sample bets for markets"""
    print(f"Seeding {num_bets} bets...")

    bets = []
    for i in range(num_bets):
        market = random.choice(markets)
        outcome = random.choice(['YES', 'NO'])

        # Create bets with various sizes, including some whale bets
        if random.random() < 0.1:  # 10% whale bets
            bet_size = random.uniform(10000, 500000)
        else:
            bet_size = random.uniform(100, 10000)

        bet = Bet(
            market_id=market.id,
            bet_size_usd=bet_size,
            outcome=outcome,
            timestamp=datetime.utcnow() - timedelta(hours=random.randint(0, 168)),  # Last 7 days
            transaction_hash=f"0x{''.join(random.choices('0123456789abcdef', k=64))}",
            trader_address=random.choice(SAMPLE_ADDRESSES),
            price=market.yes_price if outcome == 'YES' else market.no_price
        )

        bets.append(bet)
        db.add(bet)

    db.commit()
    print(f"✓ Created {len(bets)} bets")
    return bets


def seed_metrics(db, markets):
    """Create aggregated metrics for markets"""
    print("Seeding aggregated metrics...")

    periods = ['1h', '6h', '24h', '7d', '30d']
    metrics = []

    for market in markets:
        for period in periods:
            metric = AggregatedMetric(
                market_id=market.id,
                period=period,
                largest_bet=random.uniform(1000, 50000),
                total_volume=random.uniform(5000, 500000),
                bet_count=random.randint(10, 500),
                whale_count=random.randint(0, 10),
                calculated_at=datetime.utcnow()
            )
            metrics.append(metric)
            db.add(metric)

    db.commit()
    print(f"✓ Created {len(metrics)} metric records")
    return metrics


def seed_whale_activity(db):
    """Create whale activity records"""
    print("Seeding whale activity...")

    periods = ['7d', '30d']
    whales = []

    for address in SAMPLE_ADDRESSES:
        for period in periods:
            whale = WhaleActivity(
                trader_address=address,
                period=period,
                total_volume=random.uniform(50000, 2000000),
                bet_count=random.randint(10, 200),
                markets_count=random.randint(3, 20),
                largest_bet=random.uniform(10000, 500000),
                wins=random.randint(5, 50),
                losses=random.randint(5, 50),
                last_activity=datetime.utcnow() - timedelta(hours=random.randint(0, 168)),
                calculated_at=datetime.utcnow()
            )
            whales.append(whale)
            db.add(whale)

    db.commit()
    print(f"✓ Created {len(whales)} whale activity records")
    return whales


def main():
    """Main seeding function"""
    print("\n" + "="*50)
    print("Polymarket Aggregator - Sample Data Seeder")
    print("="*50 + "\n")

    # Initialize database
    print("Initializing database...")
    init_db()
    print("✓ Database initialized\n")

    # Create session
    db = SessionLocal()

    try:
        # Check if data already exists
        existing_markets = db.query(Market).count()
        if existing_markets > 0:
            response = input(f"\n⚠️  Database already contains {existing_markets} markets. Clear and reseed? (yes/no): ")
            if response.lower() != 'yes':
                print("Seeding cancelled.")
                return

            # Clear existing data
            print("\nClearing existing data...")
            db.query(WhaleActivity).delete()
            db.query(AggregatedMetric).delete()
            db.query(Bet).delete()
            db.query(Market).delete()
            db.commit()
            print("✓ Existing data cleared\n")

        # Seed data
        markets = seed_markets(db, num_markets=20)
        bets = seed_bets(db, markets, num_bets=500)
        metrics = seed_metrics(db, markets)
        whales = seed_whale_activity(db)

        print("\n" + "="*50)
        print("✓ Sample data seeding completed successfully!")
        print("="*50)
        print(f"\nSummary:")
        print(f"  - Markets: {len(markets)}")
        print(f"  - Bets: {len(bets)}")
        print(f"  - Metrics: {len(metrics)}")
        print(f"  - Whale Records: {len(whales)}")
        print("\nYou can now start the API server and view the data.")
        print("Run: python app.py\n")

    except Exception as e:
        print(f"\n❌ Error seeding data: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
