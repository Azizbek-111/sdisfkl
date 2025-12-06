"""
Expense tracking API endpoints.
"""

from fastapi import APIRouter, HTTPException, Query, status, Depends
from typing import Optional, Dict, Any
import logging

from app.models.schemas import AddExpenseRequest, Expense, SpendingSummary
from app.core.supabase_client import get_supabase_client
from app.models.utils import parse_period
from app.core.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/expenses", tags=["expenses"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def add_expense(
    request: AddExpenseRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Add a new expense record.

    Requires authentication via JWT token.

    Args:
        request: AddExpenseRequest with amount, category, and optional note
        current_user: Authenticated user from JWT

    Returns:
        Created expense record
    """
    try:
        db = get_supabase_client()

        expense = await db.add_expense(
            user_id=current_user["id"],
            amount=request.amount,
            category=request.category.value,
            note=request.note,
            timestamp=request.timestamp
        )

        logger.info(f"Created expense: {expense.get('id')}")

        return {
            "success": True,
            "message": f"Expense of ${request.amount:.2f} recorded",
            "expense": expense
        }

    except Exception as e:
        logger.error(f"Error adding expense: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add expense: {str(e)}"
        )


@router.get("/summary", response_model=SpendingSummary)
async def get_spending_summary(
    period: str = Query("last_30d", description="Time period (e.g., 'last_7d', 'last_30d', 'this_month')"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get spending summary for the current user within a specified period.

    Requires authentication via JWT token.

    Args:
        period: Time period string (e.g., 'last_7d', 'last_30d', 'this_month')
        current_user: Authenticated user from JWT

    Returns:
        SpendingSummary with totals and category breakdown
    """
    try:
        db = get_supabase_client()
        user_id = current_user["id"]

        # Parse period into dates
        start_date, end_date = parse_period(period)

        # Get summary
        summary = await db.get_spending_summary(user_id, start_date, end_date)

        logger.info(f"Retrieved spending summary for user {user_id}: ${summary.total:.2f}")

        return summary

    except Exception as e:
        logger.error(f"Error getting spending summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get spending summary: {str(e)}"
        )


@router.get("", response_model=list)
async def get_expenses(
    category: Optional[str] = Query(None, description="Filter by category"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of records"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get expense records for the current user with optional filtering.

    Requires authentication via JWT token.

    Args:
        category: Optional category filter
        limit: Maximum number of records to return
        current_user: Authenticated user from JWT

    Returns:
        List of expense records
    """
    try:
        db = get_supabase_client()
        user_id = current_user["id"]

        expenses = await db.get_expenses(
            user_id=user_id,
            category=category,
            limit=limit
        )

        logger.info(f"Retrieved {len(expenses)} expenses for user {user_id}")

        return expenses

    except Exception as e:
        logger.error(f"Error getting expenses: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get expenses: {str(e)}"
        )
