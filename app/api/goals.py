"""
Financial goals API endpoints with full CRUD operations.
"""

from fastapi import APIRouter, HTTPException, Query, status, Depends
from typing import Dict, Any, List
from datetime import datetime
import logging

from app.models.schemas import (
    CreateGoalRequest,
    UpdateGoalRequest,
    GoalSummary,
    GoalDetail,
    ContributionHistory,
)
from app.core.supabase_client import get_supabase_client
from app.core.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/goals", tags=["goals"])


# ============================================================================
# Helper Functions
# ============================================================================

def calculate_days_left(deadline: datetime) -> int:
    """Calculate days left until deadline"""
    if not deadline:
        return None
    delta = deadline.date() - datetime.utcnow().date()
    return max(0, delta.days)


def calculate_progress(current: float, target: float) -> float:
    """Calculate progress percentage"""
    if target <= 0:
        return 0.0
    return min(100.0, round((current / target) * 100, 2))


# ============================================================================
# List Goals
# ============================================================================

@router.get("", response_model=List[GoalSummary])
async def get_goals(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Get all goals for the current user.

    Returns a list of goal summaries with progress, contributions, and metadata.

    Requires authentication via JWT token.
    """
    db = get_supabase_client()
    user_id = current_user["id"]

    try:
        # Fetch all goals for this user
        response = (
            db.client.table("goals")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )

        goals = []
        for goal_data in response.data:
            progress = calculate_progress(
                goal_data.get("current_amount", 0),
                goal_data.get("target_amount", 1)
            )

            days_left = None
            if goal_data.get("deadline"):
                deadline = datetime.fromisoformat(goal_data["deadline"].replace("Z", "+00:00"))
                days_left = calculate_days_left(deadline)

            goal_summary = GoalSummary(
                id=goal_data["id"],
                name=goal_data["name"],
                icon=goal_data.get("icon", "🎯"),
                description=goal_data.get("description"),
                progress=progress,
                current_contribution=goal_data.get("current_amount", 0),
                total_contribution=goal_data.get("target_amount", 0),
                days_left=days_left,
                monthly_recurring_contribution=goal_data.get("monthly_recurring_contribution", 0),
                color=goal_data.get("color", "#4CAF50")
            )
            goals.append(goal_summary)

        logger.info(f"Retrieved {len(goals)} goals for user {user_id}")
        return goals

    except Exception as e:
        logger.error(f"Error fetching goals: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch goals: {str(e)}"
        )


# ============================================================================
# Get Goal Detail
# ============================================================================

@router.get("/{goal_id}", response_model=GoalDetail)
async def get_goal_detail(
    goal_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get detailed information for a specific goal, including contribution history.

    Requires authentication via JWT token.
    """
    db = get_supabase_client()
    user_id = current_user["id"]

    try:
        # Fetch goal
        response = (
            db.client.table("goals")
            .select("*")
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Goal not found"
            )

        goal_data = response.data[0]

        # Fetch contribution history
        contributions_response = (
            db.client.table("goal_contributions")
            .select("*")
            .eq("goal_id", goal_id)
            .order("contribution_date", desc=True)
            .execute()
        )

        contribution_history = [
            ContributionHistory(
                amount=c["amount"],
                date=c["contribution_date"],
                currency_type=c.get("currency_type", "USD")
            )
            for c in contributions_response.data
        ]

        # Calculate days left
        days_left = None
        if goal_data.get("deadline"):
            deadline = datetime.fromisoformat(goal_data["deadline"].replace("Z", "+00:00"))
            days_left = calculate_days_left(deadline)

        detail = GoalDetail(
            id=goal_data["id"],
            name=goal_data["name"],
            icon=goal_data.get("icon", "🎯"),
            description=goal_data.get("description"),
            current_contribution=goal_data.get("current_amount", 0),
            total_contribution=goal_data.get("target_amount", 0),
            days_left=days_left,
            monthly_recurring_contribution=goal_data.get("monthly_recurring_contribution", 0),
            color=goal_data.get("color", "#4CAF50"),
            contribution_history=contribution_history
        )

        logger.info(f"Retrieved goal detail: {goal_id}")
        return detail

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching goal detail: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch goal: {str(e)}"
        )


# ============================================================================
# Create Goal
# ============================================================================

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_goal(
    request: CreateGoalRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Create a new financial goal.

    Requires authentication via JWT token.
    """
    db = get_supabase_client()
    user_id = current_user["id"]

    try:
        goal_data = {
            "user_id": user_id,
            "name": request.name,
            "icon": request.icon or "🎯",
            "description": request.description,
            "target_amount": request.target_amount,
            "current_amount": request.current_amount,
            "deadline": request.deadline.isoformat() if request.deadline else None,
            "color": request.color or "#4CAF50",
            "monthly_recurring_contribution": request.monthly_recurring_contribution or 0,
            "status": "active"
        }

        response = db.client.table("goals").insert(goal_data).execute()

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create goal"
            )

        goal = response.data[0]
        logger.info(f"Created goal: {goal['id']} for user {user_id}")

        return {
            "success": True,
            "message": f"Goal '{request.name}' created successfully",
            "goal": goal
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating goal: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create goal: {str(e)}"
        )


# ============================================================================
# Update Goal
# ============================================================================

@router.put("/{goal_id}", status_code=status.HTTP_200_OK)
async def update_goal(
    goal_id: str,
    request: UpdateGoalRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Update an existing goal.

    Only provided fields will be updated. Null/missing fields are ignored.

    Requires authentication via JWT token.
    """
    db = get_supabase_client()
    user_id = current_user["id"]

    try:
        # Verify goal exists and belongs to user
        existing = (
            db.client.table("goals")
            .select("id")
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not existing.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Goal not found"
            )

        # Build update data
        update_data = {}

        if request.name is not None:
            update_data["name"] = request.name
        if request.icon is not None:
            update_data["icon"] = request.icon
        if request.description is not None:
            update_data["description"] = request.description
        if request.target_amount is not None:
            update_data["target_amount"] = request.target_amount
        if request.current_amount is not None:
            update_data["current_amount"] = request.current_amount
        if request.deadline is not None:
            update_data["deadline"] = request.deadline.isoformat()
        if request.color is not None:
            update_data["color"] = request.color

        if not update_data:
            return {
                "success": True,
                "message": "No changes to update"
            }

        # Update goal
        response = (
            db.client.table("goals")
            .update(update_data)
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update goal"
            )

        logger.info(f"Updated goal: {goal_id}")

        return {
            "success": True,
            "message": "Goal updated successfully",
            "goal": response.data[0]
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating goal: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update goal: {str(e)}"
        )


# ============================================================================
# Delete Goal
# ============================================================================

@router.delete("/{goal_id}", status_code=status.HTTP_200_OK)
async def delete_goal(
    goal_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Delete a goal.

    This will also delete all associated contribution history.

    Requires authentication via JWT token.
    """
    db = get_supabase_client()
    user_id = current_user["id"]

    try:
        # Verify goal exists and belongs to user
        existing = (
            db.client.table("goals")
            .select("id, name")
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not existing.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Goal not found"
            )

        goal_name = existing.data[0]["name"]

        # Delete goal (contributions will be cascade deleted due to foreign key)
        db.client.table("goals").delete().eq("id", goal_id).eq("user_id", user_id).execute()

        logger.info(f"Deleted goal: {goal_id} for user {user_id}")

        return {
            "success": True,
            "message": f"Goal '{goal_name}' deleted successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting goal: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete goal: {str(e)}"
        )


# ============================================================================
# Update Goal Progress (Legacy endpoint - kept for backwards compatibility)
# ============================================================================

@router.patch("/{goal_id}/progress")
async def update_goal_progress(
    goal_id: str,
    current_amount: float = Query(..., ge=0, description="New current amount"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Update the current saved amount for a goal.

    Legacy endpoint kept for backwards compatibility.
    Consider using PUT /goals/{goal_id} instead.

    Requires authentication via JWT token.
    """
    db = get_supabase_client()
    user_id = current_user["id"]

    try:
        # Verify goal belongs to user
        existing = (
            db.client.table("goals")
            .select("id")
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not existing.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Goal not found"
            )

        # Update progress
        response = (
            db.client.table("goals")
            .update({"current_amount": current_amount})
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        logger.info(f"Updated goal {goal_id} progress to ${current_amount:.2f}")

        return {
            "success": True,
            "message": f"Goal progress updated to ${current_amount:.2f}",
            "goal": response.data[0] if response.data else {}
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating goal progress: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update goal: {str(e)}"
        )
