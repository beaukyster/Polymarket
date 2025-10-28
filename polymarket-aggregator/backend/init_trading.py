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
    logger.info("1. Run whale tracker: python -c 'from database import get_db; from whale_tracker import WhaleTracker; tracker = WhaleTracker(next(get_db())); tracker.update_all_whale_profiles()'")
    logger.info("2. Start scheduler: python scheduler.py")
    logger.info("3. View dashboard: http://localhost:3000")

if __name__ == "__main__":
    main()
