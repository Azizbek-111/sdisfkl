"""
Admin API endpoints.
Handles withdrawal processing and system management.
"""

from fastapi import APIRouter, HTTPException, Depends, status
from typing import Dict, Any, List
import logging
from datetime import datetime

from app.models.schemas import (
    WithdrawalResponse,
    WithdrawalStatusUpdate,
)
from app.core.auth import get_current_admin
from app.core.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/withdrawals", response_model=List[WithdrawalResponse])
async def get_all_withdrawals(
    current_user: Dict[str, Any] = Depends(get_current_admin),
    status_filter: str = None
):
    """Get all withdrawal requests (admin only)."""
    db = get_supabase_client()

    try:
        query = db.client.table("withdrawals").select("*")

        if status_filter:
            query = query.eq("status", status_filter.upper())

        response = query.order("created_at", desc=True).execute()

        return [WithdrawalResponse(**w) for w in response.data]

    except Exception as e:
        logger.error(f"Error fetching withdrawals: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch withdrawals"
        )


@router.post("/withdrawals/{withdrawal_id}/status")
async def update_withdrawal_status(
    withdrawal_id: str,
    request: WithdrawalStatusUpdate,
    current_user: Dict[str, Any] = Depends(get_current_admin)
):
    """Update the status of a withdrawal request (admin only)."""
    db = get_supabase_client()

    try:
        # Get withdrawal
        withdrawal = (
            db.client.table("withdrawals")
            .select("*")
            .eq("id", withdrawal_id)
            .execute()
        )

        if not withdrawal.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Withdrawal not found"
            )

        withdrawal = withdrawal.data[0]
        old_status = withdrawal["status"]
        new_status = request.status.value

        # Validate status transition
        valid_transitions = {
            "PENDING": ["PROCESSING", "REJECTED", "COMPLETED"],
            "PROCESSING": ["COMPLETED", "REJECTED"],
            "COMPLETED": [],
            "REJECTED": []
        }

        if new_status not in valid_transitions.get(old_status, []):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status transition from {old_status} to {new_status}"
            )

        # Update withdrawal
        update_data = {
            "status": new_status,
            "processed_by": current_user["id"],
            "updated_at": datetime.utcnow().isoformat()
        }

        if new_status == "COMPLETED":
            update_data["processed_at"] = datetime.utcnow().isoformat()

            # Update customer's total_withdrawn
            profile = (
                db.client.table("customer_profiles")
                .select("*")
                .eq("id", withdrawal["customer_id"])
                .execute()
            )

            if profile.data:
                new_total_withdrawn = float(profile.data[0]["total_withdrawn"]) + float(withdrawal["amount"])
                db.client.table("customer_profiles").update({
                    "total_withdrawn": new_total_withdrawn,
                    "updated_at": datetime.utcnow().isoformat()
                }).eq("id", withdrawal["customer_id"]).execute()

        if new_status == "REJECTED":
            if not request.rejection_reason:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Rejection reason is required"
                )
            update_data["rejection_reason"] = request.rejection_reason

            # Refund the amount back to wallet
            profile = (
                db.client.table("customer_profiles")
                .select("*")
                .eq("id", withdrawal["customer_id"])
                .execute()
            )

            if profile.data:
                new_balance = float(profile.data[0]["wallet_balance"]) + float(withdrawal["amount"])
                db.client.table("customer_profiles").update({
                    "wallet_balance": new_balance,
                    "updated_at": datetime.utcnow().isoformat()
                }).eq("id", withdrawal["customer_id"]).execute()

                # Create refund transaction
                db.client.table("wallet_transactions").insert({
                    "customer_id": withdrawal["customer_id"],
                    "type": "REFUND",
                    "amount": float(withdrawal["amount"]),
                    "balance_after": new_balance,
                    "reference_type": "withdrawal",
                    "reference_id": withdrawal_id,
                    "description": f"Withdrawal rejected: {request.rejection_reason}"
                }).execute()

        db.client.table("withdrawals").update(update_data).eq("id", withdrawal_id).execute()

        logger.info(f"Withdrawal {withdrawal_id} status updated: {old_status} -> {new_status}")

        return {
            "success": True,
            "message": f"Withdrawal status updated to {new_status}",
            "withdrawal_id": withdrawal_id
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating withdrawal status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update withdrawal status: {str(e)}"
        )


@router.get("/stats")
async def get_admin_stats(current_user: Dict[str, Any] = Depends(get_current_admin)):
    """Get platform statistics (admin only)."""
    db = get_supabase_client()

    try:
        # Count users by role
        customers = db.client.table("app_users").select("id").eq("role", "CUSTOMER").execute()
        cafes = db.client.table("app_users").select("id").eq("role", "CAFE").execute()

        # Count campaigns
        active_campaigns = db.client.table("campaigns").select("id").eq("status", "ACTIVE").execute()
        total_campaigns = db.client.table("campaigns").select("id").execute()

        # Count submissions
        pending_submissions = db.client.table("video_submissions").select("id").eq("status", "PENDING").execute()
        approved_submissions = db.client.table("video_submissions").select("id").eq("status", "APPROVED").execute()

        # Count withdrawals
        pending_withdrawals = db.client.table("withdrawals").select("id, amount").eq("status", "PENDING").execute()

        pending_withdrawal_amount = sum(float(w["amount"]) for w in (pending_withdrawals.data or []))

        return {
            "users": {
                "customers": len(customers.data) if customers.data else 0,
                "cafes": len(cafes.data) if cafes.data else 0
            },
            "campaigns": {
                "active": len(active_campaigns.data) if active_campaigns.data else 0,
                "total": len(total_campaigns.data) if total_campaigns.data else 0
            },
            "submissions": {
                "pending": len(pending_submissions.data) if pending_submissions.data else 0,
                "approved": len(approved_submissions.data) if approved_submissions.data else 0
            },
            "withdrawals": {
                "pending_count": len(pending_withdrawals.data) if pending_withdrawals.data else 0,
                "pending_amount": pending_withdrawal_amount
            }
        }

    except Exception as e:
        logger.error(f"Error fetching admin stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch statistics"
        )
