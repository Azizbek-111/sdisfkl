"""
QR Code API endpoints.
Handles QR code lookup for campaign information.
Each campaign has a unique QR code for customers to scan.
"""

from fastapi import APIRouter, HTTPException, status
from typing import Dict, Any
import logging

from app.models.schemas import CampaignQRInfo
from app.core.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/qr", tags=["qr"])


@router.get("/{qr_code_id}", response_model=CampaignQRInfo)
async def get_campaign_by_qr(qr_code_id: str):
    """
    Get campaign and cafe information from QR code ID.

    This is a public endpoint - no authentication required.
    Used when a customer scans a campaign's QR code.
    Each campaign has its own unique QR code (format: camp_xxxx).
    """
    db = get_supabase_client()

    try:
        # Find campaign by QR code ID
        campaign_response = (
            db.client.table("campaigns")
            .select("*")
            .eq("qr_code_id", qr_code_id)
            .eq("status", "ACTIVE")
            .execute()
        )

        if not campaign_response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaign not found. Invalid or expired QR code."
            )

        campaign = campaign_response.data[0]

        # Get cafe info
        cafe_response = (
            db.client.table("cafe_profiles")
            .select("*")
            .eq("id", campaign["cafe_id"])
            .eq("is_active", True)
            .execute()
        )

        if not cafe_response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cafe not found or inactive."
            )

        cafe = cafe_response.data[0]

        return CampaignQRInfo(
            campaign_id=campaign["id"],
            campaign_title=campaign["title"],
            campaign_description=campaign.get("description"),
            campaign_instructions=campaign.get("instructions"),
            hashtags=campaign.get("hashtags"),
            platforms=campaign.get("platforms", []),
            views_per_unit=campaign["views_per_unit"],
            pay_per_unit=float(campaign["pay_per_unit"]),
            min_followers=campaign.get("min_followers", 0),
            qr_code_id=qr_code_id,
            cafe_id=cafe["id"],
            cafe_name=cafe["business_name"],
            cafe_logo_url=cafe.get("logo_url"),
            cafe_city=cafe.get("city"),
            cafe_country=cafe.get("country")
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching campaign by QR: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch campaign information"
        )
