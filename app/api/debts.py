"""
Debt management API endpoints.
"""

from fastapi import APIRouter, HTTPException, Query, status, Depends
from typing import Optional, Dict, Any
import logging

from app.models.schemas import AddDebtRequest, DebtSummary
from app.core.supabase_client import get_supabase_client
from app.core.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/debts", tags=["debts"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def add_debt(
    request: AddDebtRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Add a new debt record.

    Requires authentication via JWT token.

    Args:
        request: AddDebtRequest with creditor, amounts, and payment info
        current_user: Authenticated user from JWT

    Returns:
        Created debt record
    """
    try:
        db = get_supabase_client()

        debt = await db.add_debt(
            user_id=current_user["id"],
            creditor=request.creditor,
            total_amount=request.total_amount,
            remaining_amount=request.remaining_amount,
            monthly_payment=request.monthly_payment,
            due_date=request.due_date
        )

        logger.info(f"Created debt: {debt.get('id')}")

        return {
            "success": True,
            "message": f"Debt to {request.creditor} recorded",
            "debt": debt
        }

    except Exception as e:
        logger.error(f"Error adding debt: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add debt: {str(e)}"
        )


@router.get("/summary", response_model=DebtSummary)
async def get_debt_summary(
    month: Optional[str] = Query(None, description="Month in YYYY-MM format (defaults to current)"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get debt summary for the current user, optionally for a specific month.

    Requires authentication via JWT token.

    Args:
        month: Optional month string (e.g., "2025-01")
        current_user: Authenticated user from JWT

    Returns:
        DebtSummary with all debts and totals
    """
    try:
        db = get_supabase_client()
        user_id = current_user["id"]

        summary = await db.get_debt_summary(user_id, month)

        logger.info(f"Retrieved debt summary for user {user_id}: ${summary.total_debt:.2f}")

        return summary

    except Exception as e:
        logger.error(f"Error getting debt summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get debt summary: {str(e)}"
        )
