"""
Affiliate API endpoints.
Handles QR code scanning and affiliate link creation.
"""

from fastapi import APIRouter, HTTPException, Depends, status
from typing import Dict, Any
import logging

from app.models.schemas import (
    AffiliateLinkCreate,
    AffiliateLinkResponse,
)
from app.core.auth import get_current_customer, get_customer_profile
from app.core.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/affiliates", tags=["affiliates"])


@router.post("/link", response_model=AffiliateLinkResponse, status_code=status.HTTP_201_CREATED)
async def create_affiliate_link(
    request: AffiliateLinkCreate,
    customer_profile: Dict[str, Any] = Depends(get_customer_profile)
):
    """
    Create an affiliate link from campaign QR code scan.

    The QR code contains a qr_code_id which identifies a specific campaign.
    Campaign QR codes have format: camp_xxxx
    This creates a link between the customer and the cafe that owns the campaign.
    """
    db = get_supabase_client()

    try:
        # Campaign QR codes start with 'camp_'
        # Find campaign by QR code ID
        campaign = (
            db.client.table("campaigns")
            .select("*")
            .eq("qr_code_id", request.qr_code_id)
            .eq("status", "ACTIVE")
            .execute()
        )

        if not campaign.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaign not found. Invalid or expired QR code."
            )

        campaign = campaign.data[0]
        cafe_id = campaign["cafe_id"]

        # Get cafe info
        cafe = (
            db.client.table("cafe_profiles")
            .select("*")
            .eq("id", cafe_id)
            .eq("is_active", True)
            .execute()
        )

        if not cafe.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cafe not found or inactive."
            )

        cafe = cafe.data[0]

        # Check if link already exists
        existing = (
            db.client.table("affiliate_links")
            .select("*")
            .eq("customer_id", customer_profile["id"])
            .eq("cafe_id", cafe["id"])
            .execute()
        )

        if existing.data:
            # Link exists, reactivate if inactive
            link = existing.data[0]
            if not link["is_active"]:
                db.client.table("affiliate_links").update({
                    "is_active": True
                }).eq("id", link["id"]).execute()
                link["is_active"] = True

            # Count active campaigns
            campaigns = (
                db.client.table("campaigns")
                .select("id")
                .eq("cafe_id", cafe["id"])
                .eq("status", "ACTIVE")
                .execute()
            )

            return AffiliateLinkResponse(
                id=link["id"],
                customer_id=link["customer_id"],
                cafe_id=link["cafe_id"],
                cafe_name=cafe["business_name"],
                cafe_logo_url=cafe.get("logo_url"),
                is_active=True,
                created_at=link["created_at"],
                active_campaigns_count=len(campaigns.data) if campaigns.data else 0
            )

        # Create new link
        link_data = {
            "customer_id": customer_profile["id"],
            "cafe_id": cafe["id"],
            "linked_via_qr": True,
            "is_active": True
        }

        response = db.client.table("affiliate_links").insert(link_data).execute()

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create affiliate link"
            )

        link = response.data[0]

        # Count active campaigns
        campaigns = (
            db.client.table("campaigns")
            .select("id")
            .eq("cafe_id", cafe["id"])
            .eq("status", "ACTIVE")
            .execute()
        )

        logger.info(f"Affiliate link created: {link['id']} (customer: {customer_profile['id']}, cafe: {cafe['id']}, via campaign: {campaign['id']})")

        return AffiliateLinkResponse(
            id=link["id"],
            customer_id=link["customer_id"],
            cafe_id=link["cafe_id"],
            cafe_name=cafe["business_name"],
            cafe_logo_url=cafe.get("logo_url"),
            is_active=True,
            created_at=link["created_at"],
            active_campaigns_count=len(campaigns.data) if campaigns.data else 0
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating affiliate link: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create affiliate link: {str(e)}"
        )


@router.get("/my", response_model=list)
async def get_my_affiliates(customer_profile: Dict[str, Any] = Depends(get_customer_profile)):
    """Get list of cafes the customer is affiliated with (same as /customer/affiliates)."""
    db = get_supabase_client()

    try:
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

            # Count active campaigns
            campaigns = (
                db.client.table("campaigns")
                .select("id")
                .eq("cafe_id", cafe.get("id"))
                .eq("status", "ACTIVE")
                .execute()
            )

            # Calculate total earned from this cafe
            submissions = (
                db.client.table("video_submissions")
                .select("payout_amount")
                .eq("customer_id", customer_profile["id"])
                .eq("cafe_id", cafe.get("id"))
                .eq("status", "APPROVED")
                .execute()
            )

            total_earned = sum(float(s["payout_amount"]) for s in (submissions.data or []))

            affiliates.append({
                "id": link["id"],
                "cafe_id": link["cafe_id"],
                "cafe_name": cafe.get("business_name", "Unknown"),
                "cafe_logo_url": cafe.get("logo_url"),
                "is_active": link["is_active"],
                "created_at": link["created_at"],
                "active_campaigns_count": len(campaigns.data) if campaigns.data else 0,
                "total_earned": total_earned
            })

        return affiliates

    except Exception as e:
        logger.error(f"Error fetching affiliates: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch affiliates"
        )
