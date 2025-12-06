"""
Utility functions for data processing and formatting.
"""

from datetime import datetime, timedelta
from typing import Optional, Tuple


def parse_period(period: str) -> Tuple[datetime, datetime]:
    """
    Parse a period string into start and end datetime objects.

    Supported formats:
    - 'last_7d', 'last_14d', 'last_30d'
    - 'this_month', 'last_month'
    - 'this_year'

    Returns:
        Tuple of (start_datetime, end_datetime)
    """
    now = datetime.utcnow()

    if period == "last_7d":
        start = now - timedelta(days=7)
        end = now
    elif period == "last_14d":
        start = now - timedelta(days=14)
        end = now
    elif period == "last_30d":
        start = now - timedelta(days=30)
        end = now
    elif period == "this_month":
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end = now
    elif period == "last_month":
        first_of_this_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end = first_of_this_month - timedelta(days=1)
        start = end.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    elif period == "this_year":
        start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        end = now
    else:
        # Default to last 30 days
        start = now - timedelta(days=30)
        end = now

    return start, end


def format_currency(amount: float, currency: str = "USD") -> str:
    """
    Format a number as currency.

    Args:
        amount: The amount to format
        currency: Currency code (default: USD)

    Returns:
        Formatted currency string
    """
    if currency == "USD":
        return f"${amount:,.2f}"
    return f"{amount:,.2f} {currency}"


def calculate_progress_percentage(current: float, target: float) -> float:
    """
    Calculate progress percentage.

    Args:
        current: Current amount
        target: Target amount

    Returns:
        Progress percentage (0-100)
    """
    if target <= 0:
        return 0.0
    percentage = (current / target) * 100
    return min(percentage, 100.0)  # Cap at 100%


def generate_thread_id() -> str:
    """
    Generate a unique thread ID for chat conversations.

    Returns:
        Thread ID string
    """
    from uuid import uuid4
    return f"thread_{uuid4().hex[:12]}"


def generate_message_id() -> str:
    """
    Generate a unique message ID.

    Returns:
        Message ID string
    """
    from uuid import uuid4
    return f"msg_{uuid4().hex[:16]}"
