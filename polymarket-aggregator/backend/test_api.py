"""
Simple script to test API endpoints
"""
import requests
import json
from datetime import datetime

API_BASE_URL = "http://localhost:8000"


def print_section(title):
    """Print a formatted section header"""
    print("\n" + "="*60)
    print(f" {title}")
    print("="*60)


def test_health():
    """Test health endpoint"""
    print_section("Health Check")
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_markets():
    """Test markets endpoint"""
    print_section("Markets (limit 5)")
    try:
        response = requests.get(f"{API_BASE_URL}/api/markets", params={"limit": 5})
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Total markets: {data.get('total', 0)}")
        print(f"\nFirst market:")
        if data.get('results'):
            print(json.dumps(data['results'][0], indent=2))
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_largest_bets():
    """Test largest bets endpoint"""
    print_section("Largest Bets (limit 5)")
    try:
        response = requests.get(
            f"{API_BASE_URL}/api/bets/largest",
            params={"period": "24h", "limit": 5}
        )
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Total bets: {data.get('total', 0)}")
        print(f"\nLargest bet:")
        if data.get('results'):
            bet = data['results'][0]
            print(f"  Size: {bet.get('bet_size_formatted')}")
            print(f"  Market: {bet.get('market_question')}")
            print(f"  Outcome: {bet.get('outcome')}")
            print(f"  Time: {bet.get('time_ago')}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_high_volume():
    """Test high volume markets endpoint"""
    print_section("High Volume Markets (limit 5)")
    try:
        response = requests.get(
            f"{API_BASE_URL}/api/markets/high-volume",
            params={"period": "24h", "limit": 5}
        )
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Total markets: {data.get('total', 0)}")
        print(f"\nTop market:")
        if data.get('results'):
            market = data['results'][0]
            print(f"  Question: {market.get('question')}")
            print(f"  Volume: {market.get('volume_formatted')}")
            print(f"  Bets: {market.get('bet_count')}")
            print(f"  Whales: {market.get('whale_count')}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_whales():
    """Test whale activity endpoint"""
    print_section("Whale Activity (limit 5)")
    try:
        response = requests.get(
            f"{API_BASE_URL}/api/whales",
            params={"period": "7d", "limit": 5}
        )
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Total whales: {data.get('total', 0)}")
        print(f"\nTop whale:")
        if data.get('results'):
            whale = data['results'][0]
            print(f"  Address: {whale.get('trader_address_short')}")
            print(f"  Volume: {whale.get('volume_formatted')}")
            print(f"  Bets: {whale.get('bet_count')}")
            print(f"  Markets: {whale.get('markets_count')}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_categories():
    """Test categories endpoint"""
    print_section("Categories")
    try:
        response = requests.get(f"{API_BASE_URL}/api/categories")
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Categories found: {len(data.get('categories', []))}")
        print("\nCategories:")
        for cat in data.get('categories', []):
            print(f"  - {cat.get('category')}: {cat.get('market_count')} markets, {cat.get('volume_formatted')} volume")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print(" Polymarket Aggregator API Tests")
    print("="*60)
    print(f" Base URL: {API_BASE_URL}")
    print(f" Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Run tests
    tests = [
        ("Health Check", test_health),
        ("Markets", test_markets),
        ("Largest Bets", test_largest_bets),
        ("High Volume", test_high_volume),
        ("Whales", test_whales),
        ("Categories", test_categories),
    ]

    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success))
        except Exception as e:
            print(f"\n❌ Test '{name}' failed with exception: {e}")
            results.append((name, False))

    # Print summary
    print_section("Test Summary")
    passed = sum(1 for _, success in results if success)
    total = len(results)

    for name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status} - {name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 All tests passed!")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")

    print()


if __name__ == "__main__":
    main()
