"""
Cafe API endpoints.
Handles cafe profile management, campaigns, and video moderation.
"""

from fastapi import APIRouter, HTTPException, Depends, status
from typing import Dict, Any, List
import logging
import uuid
from datetime import datetime
import math

from app.models.schemas import (
    CafeProfileCreate,
    CafeProfileUpdate,
    CafeProfileResponse,
    CampaignCreate,
    CampaignUpdate,
    CampaignResponse,
    VideoSubmissionResponse,
    VideoModerationApprove,
    VideoModerationEliminate,
)
from app.core.auth import get_current_cafe, get_cafe_profile, get_current_user
from app.core.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/cafe", tags=["cafe"])


# ============================================================================
# Cafe Profile Endpoints
# ============================================================================

@router.get("/profile", response_model=CafeProfileResponse)
async def get_profile(cafe_profile: Dict[str, Any] = Depends(get_cafe_profile)):
    """Get the current cafe's profile."""
    return CafeProfileResponse(**cafe_profile)


@router.patch("/profile", response_model=CafeProfileResponse)
async def update_profile(
    request: CafeProfileUpdate,
    current_user: Dict[str, Any] = Depends(get_current_cafe)
):
    """Update the current cafe's profile."""
    db = get_supabase_client()

    try:
        # Build update data
        update_data = {}
        for field, value in request.model_dump(exclude_unset=True).items():
            if value is not None:
                update_data[field] = value

        if not update_data:
            # No changes, return current profile
            response = db.client.table("cafe_profiles").select("*").eq("user_id", current_user["id"]).execute()
            return CafeProfileResponse(**response.data[0])

        update_data["updated_at"] = datetime.utcnow().isoformat()

        response = (
            db.client.table("cafe_profiles")
            .update(update_data)
            .eq("user_id", current_user["id"])
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update profile"
            )

        logger.info(f"Cafe profile updated for user {current_user['id']}")
        return CafeProfileResponse(**response.data[0])

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating cafe profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update profile: {str(e)}"
        )


# ============================================================================
# Campaign Endpoints
# ============================================================================

@router.get("/campaigns", response_model=List[CampaignResponse])
async def get_campaigns(cafe_profile: Dict[str, Any] = Depends(get_cafe_profile)):
    """Get all campaigns for the current cafe."""
    db = get_supabase_client()

    try:
        response = (
            db.client.table("campaigns")
            .select("*")
            .eq("cafe_id", cafe_profile["id"])
            .order("created_at", desc=True)
            .execute()
        )

        campaigns = []
        for campaign in response.data:
            # Get submission counts
            submissions = (
                db.client.table("video_submissions")
                .select("id, status")
                .eq("campaign_id", campaign["id"])
                .execute()
            )

            total_submissions = len(submissions.data) if submissions.data else 0
            pending_submissions = len([s for s in (submissions.data or []) if s["status"] == "PENDING"])

            campaigns.append(CampaignResponse(
                **campaign,
                submissions_count=total_submissions,
                pending_submissions_count=pending_submissions
            ))

        return campaigns

    except Exception as e:
        logger.error(f"Error fetching campaigns: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch campaigns"
        )


@router.post("/campaigns", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
async def create_campaign(
    request: CampaignCreate,
    cafe_profile: Dict[str, Any] = Depends(get_cafe_profile)
):
    """Create a new campaign with unique QR code."""
    db = get_supabase_client()

    try:
        # Generate unique QR code ID for this campaign
        qr_code_id = f"camp_{uuid.uuid4().hex[:12]}"

        campaign_data = {
            "cafe_id": cafe_profile["id"],
            "title": request.title,
            "description": request.description,
            "instructions": request.instructions,
            "hashtags": request.hashtags,
            "platforms": [p.value for p in request.platforms],
            "views_per_unit": request.views_per_unit,
            "pay_per_unit": float(request.pay_per_unit),
            "total_budget": float(request.total_budget),
            "remaining_budget": float(request.total_budget),
            "min_followers": request.min_followers,
            "status": "ACTIVE",
            "qr_code_id": qr_code_id,
            "end_date": request.end_date.isoformat() if request.end_date else None,
        }

        response = db.client.table("campaigns").insert(campaign_data).execute()

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create campaign"
            )

        logger.info(f"Campaign created: {response.data[0]['id']} with QR: {qr_code_id}")
        return CampaignResponse(**response.data[0], submissions_count=0, pending_submissions_count=0)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating campaign: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create campaign: {str(e)}"
        )


@router.patch("/campaigns/{campaign_id}", response_model=CampaignResponse)
async def update_campaign(
    campaign_id: str,
    request: CampaignUpdate,
    cafe_profile: Dict[str, Any] = Depends(get_cafe_profile)
):
    """Update a campaign."""
    db = get_supabase_client()

    try:
        # Verify campaign belongs to this cafe
        existing = (
            db.client.table("campaigns")
            .select("*")
            .eq("id", campaign_id)
            .eq("cafe_id", cafe_profile["id"])
            .execute()
        )

        if not existing.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaign not found"
            )

        # Build update data
        update_data = {}
        for field, value in request.model_dump(exclude_unset=True).items():
            if value is not None:
                if field == "platforms":
                    update_data[field] = [p.value for p in value]
                elif field == "status":
                    update_data[field] = value.value
                elif field == "end_date":
                    update_data[field] = value.isoformat()
                else:
                    update_data[field] = value

        if not update_data:
            return CampaignResponse(**existing.data[0], submissions_count=0, pending_submissions_count=0)

        # Handle budget increase
        if "total_budget" in update_data:
            old_budget = float(existing.data[0]["total_budget"])
            new_budget = float(update_data["total_budget"])
            if new_budget > old_budget:
                budget_increase = new_budget - old_budget
                update_data["remaining_budget"] = float(existing.data[0]["remaining_budget"]) + budget_increase

        update_data["updated_at"] = datetime.utcnow().isoformat()

        response = (
            db.client.table("campaigns")
            .update(update_data)
            .eq("id", campaign_id)
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update campaign"
            )

        logger.info(f"Campaign updated: {campaign_id}")
        return CampaignResponse(**response.data[0], submissions_count=0, pending_submissions_count=0)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating campaign: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update campaign: {str(e)}"
        )


@router.get("/campaigns/{campaign_id}/submissions", response_model=List[VideoSubmissionResponse])
async def get_campaign_submissions(
    campaign_id: str,
    cafe_profile: Dict[str, Any] = Depends(get_cafe_profile)
):
    """Get all submissions for a campaign."""
    db = get_supabase_client()

    try:
        # Verify campaign belongs to this cafe
        campaign = (
            db.client.table("campaigns")
            .select("id")
            .eq("id", campaign_id)
            .eq("cafe_id", cafe_profile["id"])
            .execute()
        )

        if not campaign.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaign not found"
            )

        # Get submissions
        response = (
            db.client.table("video_submissions")
            .select("*")
            .eq("campaign_id", campaign_id)
            .order("submitted_at", desc=True)
            .execute()
        )

        return [VideoSubmissionResponse(**s) for s in response.data]

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching submissions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch submissions"
        )


# ============================================================================
# Video Moderation Endpoints
# ============================================================================

@router.post("/campaigns/{campaign_id}/moderate/{submission_id}/approve")
async def approve_submission(
    campaign_id: str,
    submission_id: str,
    request: VideoModerationApprove,
    cafe_profile: Dict[str, Any] = Depends(get_cafe_profile),
    current_user: Dict[str, Any] = Depends(get_current_cafe)
):
    """
    Approve a video submission.

    Calculates payout based on views and updates:
    - Campaign remaining budget
    - Customer wallet balance
    - Submission status
    """
    db = get_supabase_client()

    try:
        # Get campaign and submission
        campaign = (
            db.client.table("campaigns")
            .select("*")
            .eq("id", campaign_id)
            .eq("cafe_id", cafe_profile["id"])
            .execute()
        )

        if not campaign.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaign not found"
            )

        campaign = campaign.data[0]

        submission = (
            db.client.table("video_submissions")
            .select("*")
            .eq("id", submission_id)
            .eq("campaign_id", campaign_id)
            .eq("status", "PENDING")
            .execute()
        )

        if not submission.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pending submission not found"
            )

        submission = submission.data[0]

        # Calculate payout
        views_per_unit = campaign["views_per_unit"]
        pay_per_unit = float(campaign["pay_per_unit"])
        payout_amount = math.floor(request.views_count / views_per_unit) * pay_per_unit

        # Check budget
        remaining_budget = float(campaign["remaining_budget"])
        if payout_amount > remaining_budget:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient budget. Available: ${remaining_budget:.2f}, Required: ${payout_amount:.2f}"
            )

        # Update campaign budget
        new_remaining = remaining_budget - payout_amount
        db.client.table("campaigns").update({
            "remaining_budget": new_remaining,
            "updated_at": datetime.utcnow().isoformat()
        }).eq("id", campaign_id).execute()

        # Update submission
        db.client.table("video_submissions").update({
            "status": "APPROVED",
            "views_count": request.views_count,
            "payout_amount": payout_amount,
            "reviewed_at": datetime.utcnow().isoformat(),
            "reviewed_by": current_user["id"],
            "updated_at": datetime.utcnow().isoformat()
        }).eq("id", submission_id).execute()

        # Update customer wallet
        customer_profile = (
            db.client.table("customer_profiles")
            .select("*")
            .eq("id", submission["customer_id"])
            .execute()
        )

        if customer_profile.data:
            profile = customer_profile.data[0]
            new_balance = float(profile["wallet_balance"]) + payout_amount
            new_total_earned = float(profile["total_earned"]) + payout_amount

            db.client.table("customer_profiles").update({
                "wallet_balance": new_balance,
                "total_earned": new_total_earned,
                "updated_at": datetime.utcnow().isoformat()
            }).eq("id", submission["customer_id"]).execute()

            # Create wallet transaction
            db.client.table("wallet_transactions").insert({
                "customer_id": submission["customer_id"],
                "type": "EARNING",
                "amount": payout_amount,
                "balance_after": new_balance,
                "reference_type": "video_submission",
                "reference_id": submission_id,
                "description": f"Payout for video submission - {campaign['title']}"
            }).execute()

        logger.info(f"Submission {submission_id} approved with payout ${payout_amount:.2f}")

        return {
            "success": True,
            "message": "Submission approved",
            "payout_amount": payout_amount,
            "views_count": request.views_count
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error approving submission: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to approve submission: {str(e)}"
        )


@router.post("/campaigns/{campaign_id}/moderate/{submission_id}/eliminate")
async def eliminate_submission(
    campaign_id: str,
    submission_id: str,
    request: VideoModerationEliminate,
    cafe_profile: Dict[str, Any] = Depends(get_cafe_profile),
    current_user: Dict[str, Any] = Depends(get_current_cafe)
):
    """Eliminate a video submission with a reason."""
    db = get_supabase_client()

    try:
        # Verify campaign belongs to this cafe
        campaign = (
            db.client.table("campaigns")
            .select("id")
            .eq("id", campaign_id)
            .eq("cafe_id", cafe_profile["id"])
            .execute()
        )

        if not campaign.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaign not found"
            )

        # Get submission
        submission = (
            db.client.table("video_submissions")
            .select("id")
            .eq("id", submission_id)
            .eq("campaign_id", campaign_id)
            .eq("status", "PENDING")
            .execute()
        )

        if not submission.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pending submission not found"
            )

        # Update submission
        db.client.table("video_submissions").update({
            "status": "ELIMINATED",
            "elimination_reason": request.reason,
            "reviewed_at": datetime.utcnow().isoformat(),
            "reviewed_by": current_user["id"],
            "updated_at": datetime.utcnow().isoformat()
        }).eq("id", submission_id).execute()

        logger.info(f"Submission {submission_id} eliminated: {request.reason}")

        return {
            "success": True,
            "message": "Submission eliminated",
            "reason": request.reason
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error eliminating submission: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to eliminate submission: {str(e)}"
        )
