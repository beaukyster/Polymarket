"""
Polymarket API client wrapper with rate limiting and error handling
"""
import requests
import time
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PolymarketClient:
    """Client for interacting with Polymarket API"""

    BASE_URL = "https://clob.polymarket.com"
    GAMMA_URL = "https://gamma-api.polymarket.com"

    def __init__(self, rate_limit_delay: float = 0.5):
        """
        Initialize Polymarket client

        Args:
            rate_limit_delay: Delay between API calls in seconds
        """
        self.rate_limit_delay = rate_limit_delay
        self.last_request_time = 0
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'PolymarketAggregator/1.0'
        })

    def _rate_limit(self):
        """Enforce rate limiting between requests"""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time
        if time_since_last_request < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - time_since_last_request)
        self.last_request_time = time.time()

    def _make_request(self, url: str, params: Optional[Dict] = None, retries: int = 3) -> Optional[Dict]:
        """
        Make HTTP request with retries and error handling

        Args:
            url: Full URL to request
            params: Query parameters
            retries: Number of retries on failure

        Returns:
            JSON response or None on failure
        """
        self._rate_limit()

        for attempt in range(retries):
            try:
                response = self.session.get(url, params=params, timeout=10)
                response.raise_for_status()
                return response.json()
            except requests.exceptions.RequestException as e:
                logger.error(f"Request failed (attempt {attempt + 1}/{retries}): {e}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error(f"All retries failed for {url}")
                    return None

    def get_markets(self, limit: int = 100, offset: int = 0, active: bool = True,
                    closed: Optional[bool] = None, order: str = "volume24hr") -> List[Dict]:
        """
        Fetch markets from Polymarket

        Args:
            limit: Number of markets to fetch
            offset: Offset for pagination
            active: Whether to fetch only active markets
            closed: Filter by closed status (None = both)
            order: Sort field (volume24hr, liquidity, endDate)

        Returns:
            List of market dictionaries
        """
        url = f"{self.GAMMA_URL}/markets"
        params = {
            'limit': limit,
            'offset': offset,
        }

        if active is not None:
            params['active'] = str(active).lower()
        if closed is not None:
            params['closed'] = str(closed).lower()
        if order:
            params['order'] = order

        try:
            data = self._make_request(url, params)
            if data and isinstance(data, list):
                return data
            return []
        except Exception as e:
            logger.error(f"Error fetching markets: {e}")
            return []

    def get_market(self, condition_id: str) -> Optional[Dict]:
        """
        Fetch single market by condition ID

        Args:
            condition_id: Market condition ID

        Returns:
            Market dictionary or None
        """
        url = f"{self.GAMMA_URL}/markets/{condition_id}"
        return self._make_request(url)

    def get_trades(self, market_id: str, limit: int = 100) -> List[Dict]:
        """
        Fetch recent trades for a market

        Args:
            market_id: Market condition ID or token ID
            limit: Number of trades to fetch

        Returns:
            List of trade dictionaries
        """
        url = f"{self.BASE_URL}/trades"
        params = {
            'market': market_id,
            'limit': limit
        }

        try:
            data = self._make_request(url, params)
            if data and isinstance(data, list):
                return data
            return []
        except Exception as e:
            logger.error(f"Error fetching trades for market {market_id}: {e}")
            return []

    def get_order_book(self, token_id: str) -> Optional[Dict]:
        """
        Fetch order book for a token

        Args:
            token_id: Token ID

        Returns:
            Order book dictionary or None
        """
        url = f"{self.BASE_URL}/book"
        params = {'token_id': token_id}
        return self._make_request(url, params)

    def get_events(self, limit: int = 100, offset: int = 0) -> List[Dict]:
        """
        Fetch events (trades, orders, etc.) from Polymarket

        Args:
            limit: Number of events to fetch
            offset: Offset for pagination

        Returns:
            List of event dictionaries
        """
        url = f"{self.GAMMA_URL}/events"
        params = {
            'limit': limit,
            'offset': offset
        }

        try:
            data = self._make_request(url, params)
            if data and isinstance(data, list):
                return data
            return []
        except Exception as e:
            logger.error(f"Error fetching events: {e}")
            return []

    def search_markets(self, query: str, limit: int = 20) -> List[Dict]:
        """
        Search markets by query string

        Args:
            query: Search query
            limit: Number of results

        Returns:
            List of matching markets
        """
        url = f"{self.GAMMA_URL}/markets"
        params = {
            'query': query,
            'limit': limit
        }

        try:
            data = self._make_request(url, params)
            if data and isinstance(data, list):
                return data
            return []
        except Exception as e:
            logger.error(f"Error searching markets: {e}")
            return []

    def get_market_trades_history(self, condition_id: str, start_ts: Optional[int] = None) -> List[Dict]:
        """
        Get trade history for a market with timestamp filtering

        Args:
            condition_id: Market condition ID
            start_ts: Start timestamp (Unix timestamp in seconds)

        Returns:
            List of trade events
        """
        # Polymarket's API may not support direct trade history queries
        # This is a placeholder for custom implementation
        # In practice, you might need to aggregate from events or use a different endpoint

        events = self.get_events(limit=1000)

        # Filter events for this market and after start_ts
        if start_ts:
            events = [e for e in events if e.get('timestamp', 0) >= start_ts]

        # Filter for trade events related to this market
        trades = [e for e in events if e.get('market') == condition_id and e.get('type') == 'trade']

        return trades
