"""
Utility functions for formatting, validation, and calculations
"""
from datetime import datetime, timedelta
from typing import Optional


def format_usd(amount: float) -> str:
    """
    Format USD amount with appropriate suffix

    Args:
        amount: Dollar amount

    Returns:
        Formatted string (e.g., "$1.2M", "$1,234.56")
    """
    if amount >= 1_000_000:
        return f"${amount / 1_000_000:.1f}M"
    elif amount >= 1_000:
        return f"${amount / 1_000:.1f}K"
    else:
        return f"${amount:.2f}"


def format_time_ago(timestamp: datetime) -> str:
    """
    Format timestamp as "X time ago"

    Args:
        timestamp: Datetime object

    Returns:
        Human-readable string (e.g., "2 hours ago")
    """
    now = datetime.utcnow()
    diff = now - timestamp

    if diff < timedelta(minutes=1):
        return "just now"
    elif diff < timedelta(hours=1):
        minutes = int(diff.total_seconds() / 60)
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    elif diff < timedelta(days=1):
        hours = int(diff.total_seconds() / 3600)
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    elif diff < timedelta(days=7):
        days = int(diff.total_seconds() / 86400)
        return f"{days} day{'s' if days != 1 else ''} ago"
    elif diff < timedelta(days=30):
        weeks = int(diff.total_seconds() / (86400 * 7))
        return f"{weeks} week{'s' if weeks != 1 else ''} ago"
    else:
        months = int(diff.total_seconds() / (86400 * 30))
        return f"{months} month{'s' if months != 1 else ''} ago"


def parse_period_to_hours(period: str) -> int:
    """
    Convert period string to hours

    Args:
        period: Period string ('1h', '6h', '24h', '7d', '30d')

    Returns:
        Number of hours
    """
    mapping = {
        '1h': 1,
        '6h': 6,
        '24h': 24,
        '7d': 168,
        '30d': 720
    }
    return mapping.get(period, 24)


def get_timestamp_for_period(period: str) -> datetime:
    """
    Get timestamp for the start of a period

    Args:
        period: Period string ('1h', '6h', '24h', '7d', '30d')

    Returns:
        Datetime object for the start of the period
    """
    hours = parse_period_to_hours(period)
    return datetime.utcnow() - timedelta(hours=hours)


def validate_outcome(outcome: str) -> bool:
    """
    Validate bet outcome

    Args:
        outcome: Outcome string

    Returns:
        True if valid, False otherwise
    """
    return outcome.upper() in ['YES', 'NO']


def calculate_percentage_change(current: float, previous: float) -> Optional[float]:
    """
    Calculate percentage change

    Args:
        current: Current value
        previous: Previous value

    Returns:
        Percentage change or None if previous is 0
    """
    if previous == 0:
        return None
    return ((current - previous) / previous) * 100


def truncate_text(text: str, max_length: int = 100) -> str:
    """
    Truncate text with ellipsis

    Args:
        text: Text to truncate
        max_length: Maximum length

    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def parse_polymarket_timestamp(ts: any) -> datetime:
    """
    Parse Polymarket timestamp to datetime

    Args:
        ts: Timestamp (could be string, int, or datetime)

    Returns:
        Datetime object
    """
    if isinstance(ts, datetime):
        return ts
    elif isinstance(ts, (int, float)):
        # Assume Unix timestamp in seconds
        return datetime.utcfromtimestamp(ts)
    elif isinstance(ts, str):
        # Try parsing ISO format
        try:
            return datetime.fromisoformat(ts.replace('Z', '+00:00'))
        except ValueError:
            # Try Unix timestamp as string
            try:
                return datetime.utcfromtimestamp(float(ts))
            except ValueError:
                # Return current time as fallback
                return datetime.utcnow()
    return datetime.utcnow()


def is_whale_bet(bet_size: float, threshold: float = 10000.0) -> bool:
    """
    Determine if a bet is a "whale" bet

    Args:
        bet_size: Bet size in USD
        threshold: Whale threshold (default $10,000)

    Returns:
        True if whale bet, False otherwise
    """
    return bet_size >= threshold
