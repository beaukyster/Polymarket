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
    return len(top_whales) > 0 or len(whale_addresses) > 0

def test_system_initialized():
    """Test if system is initialized"""
    logger.info("\n" + "="*60)
    logger.info("TEST 2: System Initialization")
    logger.info("="*60)

    db = next(get_db())

    # Get portfolio
    portfolio = db.query(PaperPortfolio).first()
    if portfolio:
        logger.info(f"✅ Portfolio: ${portfolio.current_capital:,.0f} capital")
    else:
        logger.error("❌ Portfolio not initialized")
        return False

    # Get config
    config = db.query(TradingConfig).first()
    if config:
        logger.info(f"✅ Config: Trading {'ENABLED' if config.enabled else 'DISABLED'}")
    else:
        logger.error("❌ Config not initialized")
        return False

    db.close()
    return True

def run_all_tests():
    """Run all tests"""
    logger.info("\n🧪 TESTING WHALE FOLLOWING TRADING SYSTEM")
    logger.info("="*60)

    tests = [
        ("System Initialization", test_system_initialized),
        ("Whale Tracking", test_whale_tracking),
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
