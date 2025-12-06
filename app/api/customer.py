"""
Customer API endpoints.
Handles customer profile, affiliates, video submissions, wallet, and withdrawals.
"""

from fastapi import APIRouter, HTTPException, Depends, status
from typing import Dict, Any, List
import logging
from datetime import datetime

from app.models.schemas import (
    CustomerProfileUpdate,
    CustomerProfileResponse,
    AffiliateLinkCreate,
    AffiliateLinkResponse,
    VideoSubmissionCreate,
    VideoSubmissionResponse,
    WalletResponse,
    WalletTransaction,
    WithdrawalCreate,
    WithdrawalResponse,
    CampaignPublic,
)
from app.core.auth import get_current_customer, get_customer_profile, get_current_user
from app.core.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/customer", tags=["customer"])


# ============================================================================
# Customer Profile Endpoints
# ============================================================================

@router.get("/profile", response_model=CustomerProfileResponse)
async def get_profile(customer_profile: Dict[str, Any] = Depends(get_customer_profile)):
    """Get the current customer's profile."""
    return CustomerProfileResponse(**customer_profile)


@router.patch("/profile", response_model=CustomerProfileResponse)
async def update_profile(
    request: CustomerProfileUpdate,
    customer_profile: Dict[str, Any] = Depends(get_customer_profile)
):
    """Update the current customer's profile."""
    db = get_supabase_client()

    try:
        update_data = {}
        for field, value in request.model_dump(exclude_unset=True).items():
            if value is not None:
                update_data[field] = value

        if not update_data:
            return CustomerProfileResponse(**customer_profile)

        update_data["updated_at"] = datetime.utcnow().isoformat()

        response = (
            db.client.table("customer_profiles")
            .update(update_data)
            .eq("id", customer_profile["id"])
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update profile"
            )

        logger.info(f"Customer profile updated: {customer_profile['id']}")
        return CustomerProfileResponse(**response.data[0])

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating customer profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update profile: {str(e)}"
        )


# ============================================================================
# Wallet Endpoints
# ============================================================================

@router.get("/wallet", response_model=WalletResponse)
async def get_wallet(customer_profile: Dict[str, Any] = Depends(get_customer_profile)):
    """Get wallet balance and stats."""
    db = get_supabase_client()

    try:
        # Get pending withdrawals
        pending = (
            db.client.table("withdrawals")
            .select("amount")
            .eq("customer_id", customer_profile["id"])
            .eq("status", "PENDING")
            .execute()
        )

        pending_amount = sum(float(w["amount"]) for w in (pending.data or []))

        return WalletResponse(
            balance=float(customer_profile["wallet_balance"]),
            total_earned=float(customer_profile["total_earned"]),
            total_withdrawn=float(customer_profile["total_withdrawn"]),
            pending_withdrawals=pending_amount
        )

    except Exception as e:
        logger.error(f"Error fetching wallet: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch wallet"
        )


@router.get("/wallet/transactions", response_model=List[WalletTransaction])
async def get_wallet_transactions(
    customer_profile: Dict[str, Any] = Depends(get_customer_profile),
    limit: int = 50
):
    """Get wallet transaction history."""
    db = get_supabase_client()

    try:
        response = (
            db.client.table("wallet_transactions")
            .select("*")
            .eq("customer_id", customer_profile["id"])
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )

        return [WalletTransaction(**t) for t in response.data]

    except Exception as e:
        logger.error(f"Error fetching transactions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch transactions"
        )


# ============================================================================
# Withdrawal Endpoints
# ============================================================================

@router.post("/withdrawals", response_model=WithdrawalResponse, status_code=status.HTTP_201_CREATED)
async def create_withdrawal(
    request: WithdrawalCreate,
    customer_profile: Dict[str, Any] = Depends(get_customer_profile)
):
    """Request a withdrawal from wallet balance."""
    db = get_supabase_client()

    try:
        balance = float(customer_profile["wallet_balance"])

        # Check minimum threshold (e.g., 20 USD equivalent)
        MIN_WITHDRAWAL = 20.0
        if balance < MIN_WITHDRAWAL:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Minimum withdrawal amount is ${MIN_WITHDRAWAL:.2f}"
            )

        if request.amount > balance:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient balance. Available: ${balance:.2f}"
            )

        # Create withdrawal request
        withdrawal_data = {
            "customer_id": customer_profile["id"],
            "amount": float(request.amount),
            "method": request.method.value,
            "account_details": request.account_details,
            "status": "PENDING"
        }

        response = db.client.table("withdrawals").insert(withdrawal_data).execute()

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create withdrawal request"
            )

        withdrawal = response.data[0]

        # Deduct from balance (hold until processed)
        new_balance = balance - request.amount
        db.client.table("customer_profiles").update({
            "wallet_balance": new_balance,
            "updated_at": datetime.utcnow().isoformat()
        }).eq("id", customer_profile["id"]).execute()

        # Create wallet transaction
        db.client.table("wallet_transactions").insert({
            "customer_id": customer_profile["id"],
            "type": "WITHDRAWAL",
            "amount": -request.amount,
            "balance_after": new_balance,
            "reference_type": "withdrawal",
            "reference_id": withdrawal["id"],
            "description": f"Withdrawal request via {request.method.value}"
        }).execute()

        logger.info(f"Withdrawal created: {withdrawal['id']} for ${request.amount:.2f}")
        return WithdrawalResponse(**withdrawal)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating withdrawal: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create withdrawal: {str(e)}"
        )


@router.get("/withdrawals", response_model=List[WithdrawalResponse])
async def get_withdrawals(customer_profile: Dict[str, Any] = Depends(get_customer_profile)):
    """Get withdrawal history."""
    db = get_supabase_client()

    try:
        response = (
            db.client.table("withdrawals")
            .select("*")
            .eq("customer_id", customer_profile["id"])
            .order("created_at", desc=True)
            .execute()
        )

        return [WithdrawalResponse(**w) for w in response.data]

    except Exception as e:
        logger.error(f"Error fetching withdrawals: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch withdrawals"
        )


# ============================================================================
# Affiliate Link Endpoints
# ============================================================================

@router.get("/affiliates", response_model=List[AffiliateLinkResponse])
async def get_affiliates(customer_profile: Dict[str, Any] = Depends(get_customer_profile)):
    """Get all cafes the customer is affiliated with."""
    db = get_supabase_client()

    try:
        # Get affiliate links with cafe info
        links = (
            db.client.table("affiliate_links")
            .select("*, cafe_profiles(*)")
            .eq("customer_id", customer_profile["id"])
            .eq("is_active", True)
            .order("created_at", desc=True)
            .execute()
        )

        affiliates = []
        for link in links.data:
            cafe = link.get("cafe_profiles", {})

            # Count active campaigns for this cafe
            campaigns = (
                db.client.table("campaigns")
                .select("id")
                .eq("cafe_id", cafe.get("id"))
                .eq("status", "ACTIVE")
                .execute()
            )

            affiliates.append(AffiliateLinkResponse(
                id=link["id"],
                customer_id=link["customer_id"],
                cafe_id=link["cafe_id"],
                cafe_name=cafe.get("business_name", "Unknown"),
                cafe_logo_url=cafe.get("logo_url"),
                is_active=link["is_active"],
                created_at=link["created_at"],
                active_campaigns_count=len(campaigns.data) if campaigns.data else 0
            ))

        return affiliates

    except Exception as e:
        logger.error(f"Error fetching affiliates: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch affiliates"
        )


@router.get("/affiliate/{cafe_id}", response_model=Dict[str, Any])
async def get_affiliate_detail(
    cafe_id: str,
    customer_profile: Dict[str, Any] = Depends(get_customer_profile)
):
    """Get detailed info about a specific affiliate cafe."""
    db = get_supabase_client()

    try:
        # Verify affiliate link exists
        link = (
            db.client.table("affiliate_links")
            .select("*")
            .eq("customer_id", customer_profile["id"])
            .eq("cafe_id", cafe_id)
            .eq("is_active", True)
            .execute()
        )

        if not link.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Affiliate link not found"
            )

        # Get cafe info
        cafe = (
            db.client.table("cafe_profiles")
            .select("*")
            .eq("id", cafe_id)
            .execute()
        )

        if not cafe.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cafe not found"
            )

        cafe = cafe.data[0]

        # Get active campaigns
        campaigns = (
            db.client.table("campaigns")
            .select("*")
            .eq("cafe_id", cafe_id)
            .eq("status", "ACTIVE")
            .execute()
        )

        # Get customer's submissions for this cafe
        submissions = (
            db.client.table("video_submissions")
            .select("*")
            .eq("customer_id", customer_profile["id"])
            .eq("cafe_id", cafe_id)
            .order("submitted_at", desc=True)
            .execute()
        )

        # Calculate total earned from this cafe
        total_earned = sum(
            float(s["payout_amount"])
            for s in (submissions.data or [])
            if s["status"] == "APPROVED"
        )

        return {
            "cafe": {
                "id": cafe["id"],
                "business_name": cafe["business_name"],
                "description": cafe.get("description"),
                "logo_url": cafe.get("logo_url"),
                "instagram_handle": cafe.get("instagram_handle"),
                "tiktok_handle": cafe.get("tiktok_handle"),
            },
            "total_earned": total_earned,
            "campaigns": [CampaignPublic(**c) for c in (campaigns.data or [])],
            "submissions": [VideoSubmissionResponse(**s) for s in (submissions.data or [])]
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching affiliate detail: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch affiliate detail"
        )


@router.get("/affiliate/{cafe_id}/videos", response_model=List[VideoSubmissionResponse])
async def get_affiliate_videos(
    cafe_id: str,
    customer_profile: Dict[str, Any] = Depends(get_customer_profile)
):
    """Get customer's video submissions for a specific cafe."""
    db = get_supabase_client()

    try:
        # Verify affiliate link exists
        link = (
            db.client.table("affiliate_links")
            .select("id")
            .eq("customer_id", customer_profile["id"])
            .eq("cafe_id", cafe_id)
            .execute()
        )

        if not link.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Affiliate link not found"
            )

        # Get submissions
        response = (
            db.client.table("video_submissions")
            .select("*")
            .eq("customer_id", customer_profile["id"])
            .eq("cafe_id", cafe_id)
            .order("submitted_at", desc=True)
            .execute()
        )

        return [VideoSubmissionResponse(**s) for s in response.data]

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching videos: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch videos"
        )


@router.post("/affiliate/{cafe_id}/videos", response_model=VideoSubmissionResponse, status_code=status.HTTP_201_CREATED)
async def submit_video(
    cafe_id: str,
    request: VideoSubmissionCreate,
    customer_profile: Dict[str, Any] = Depends(get_customer_profile)
):
    """Submit a new video for a campaign."""
    db = get_supabase_client()

    try:
        # Verify affiliate link exists
        link = (
            db.client.table("affiliate_links")
            .select("id")
            .eq("customer_id", customer_profile["id"])
            .eq("cafe_id", cafe_id)
            .eq("is_active", True)
            .execute()
        )

        if not link.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="You must be affiliated with this cafe to submit videos"
            )

        # Verify campaign exists and is active
        campaign = (
            db.client.table("campaigns")
            .select("*")
            .eq("id", request.campaign_id)
            .eq("cafe_id", cafe_id)
            .eq("status", "ACTIVE")
            .execute()
        )

        if not campaign.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaign not found or not active"
            )

        campaign = campaign.data[0]

        # Check if platform is allowed
        if request.platform.value not in campaign.get("platforms", []):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Platform {request.platform.value} is not allowed for this campaign"
            )

        # Check campaign budget
        if float(campaign["remaining_budget"]) <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Campaign has no remaining budget"
            )

        # Create submission
        submission_data = {
            "customer_id": customer_profile["id"],
            "campaign_id": request.campaign_id,
            "cafe_id": cafe_id,
            "post_url": request.post_url,
            "platform": request.platform.value,
            "status": "PENDING",
            "views_count": 0,
            "likes_count": 0,
            "comments_count": 0,
            "payout_amount": 0.0
        }

        response = db.client.table("video_submissions").insert(submission_data).execute()

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to submit video"
            )

        logger.info(f"Video submitted: {response.data[0]['id']}")
        return VideoSubmissionResponse(**response.data[0])

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error submitting video: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit video: {str(e)}"
        )
