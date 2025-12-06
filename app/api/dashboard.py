"""
Dashboard API endpoint for financial overview.
"""

from fastapi import APIRouter, HTTPException, status, Depends
from typing import Dict, Any
import logging

from app.models.schemas import DashboardResponse, SectorOverview
from app.core.supabase_client import get_supabase_client
from app.core.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardResponse)
async def get_dashboard(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Get dashboard overview for the current user.

    Returns:
        - net_worth: Total net worth (assets - liabilities)
        - not_invested_money: Cash/liquid assets not in investments
        - insights: List of AI-generated insights and recommendations
        - overview: Sector breakdown of portfolio

    This endpoint calculates a financial snapshot based on:
    - Goals (current savings)
    - Debts (total remaining debt)
    - Expenses (recent spending patterns)

    Requires authentication via JWT token.
    """
    db = get_supabase_client()
    user_id = current_user["id"]

    try:
        # Fetch user's financial data
        # 1. Get all goals and sum up current savings
        goals_response = (
            db.client.table("goals")
            .select("current_amount, target_amount, status")
            .eq("user_id", user_id)
            .execute()
        )

        total_savings = 0
        total_goal_targets = 0
        active_goals = 0

        for goal in goals_response.data:
            total_savings += goal.get("current_amount", 0)
            if goal.get("status") == "active":
                active_goals += 1
                total_goal_targets += goal.get("target_amount", 0)

        # 2. Get all debts and sum up remaining amounts
        debts_response = (
            db.client.table("debts")
            .select("remaining_amount, monthly_payment")
            .eq("user_id", user_id)
            .execute()
        )

        total_debt = sum(d.get("remaining_amount", 0) for d in debts_response.data)
        monthly_debt_obligations = sum(d.get("monthly_payment", 0) for d in debts_response.data)

        # 3. Get recent expenses (last 30 days)
        from datetime import datetime, timedelta
        thirty_days_ago = (datetime.utcnow() - timedelta(days=30)).isoformat()

        expenses_response = (
            db.client.table("expenses")
            .select("amount")
            .eq("user_id", user_id)
            .gte("timestamp", thirty_days_ago)
            .execute()
        )

        monthly_spending = sum(e.get("amount", 0) for e in expenses_response.data)

        # Calculate net worth
        # Net worth = Assets (savings + liquid cash estimate) - Liabilities (debts)
        # For now, we estimate liquid cash as 20% of total savings (configurable)
        liquid_cash_estimate = total_savings * 0.2
        committed_savings = total_savings - liquid_cash_estimate

        net_worth = total_savings - total_debt

        # Not invested money = liquid cash (not committed to goals)
        not_invested_money = liquid_cash_estimate

        # Generate smart insights based on data
        insights = []

        # Debt insights
        if total_debt > 0:
            debt_to_savings_ratio = (total_debt / total_savings * 100) if total_savings > 0 else float('inf')
            if debt_to_savings_ratio > 100:
                insights.append(
                    f"Your debt (${total_debt:,.2f}) exceeds your savings. Prioritize debt payoff."
                )
            elif debt_to_savings_ratio > 50:
                insights.append(
                    f"Debt is {debt_to_savings_ratio:.0f}% of savings. Consider accelerating payoff."
                )
            else:
                insights.append(
                    f"Good debt management! Debt is only {debt_to_savings_ratio:.0f}% of savings."
                )

            # Monthly payment burden
            if monthly_spending > 0:
                debt_burden = (monthly_debt_obligations / monthly_spending * 100)
                if debt_burden > 30:
                    insights.append(
                        f"Debt payments consume {debt_burden:.0f}% of monthly spending. Look for ways to reduce."
                    )
        else:
            insights.append("Excellent! You're debt-free.")

        # Goal progress insights
        if active_goals > 0:
            progress = (total_savings / total_goal_targets * 100) if total_goal_targets > 0 else 0
            if progress >= 100:
                insights.append(f"Amazing! You've met or exceeded your savings goals!")
            elif progress >= 75:
                insights.append(f"You're {progress:.0f}% towards your goals. Almost there!")
            elif progress >= 50:
                insights.append(f"Halfway there! {progress:.0f}% of goal targets reached.")
            else:
                insights.append(f"Keep going! {progress:.0f}% progress on {active_goals} goal(s).")
        else:
            insights.append("Create savings goals to stay motivated and track progress.")

        # Cash buffer insight
        if monthly_spending > 0:
            months_of_expenses = liquid_cash_estimate / monthly_spending if monthly_spending > 0 else 0
            if months_of_expenses < 1:
                insights.append("Build an emergency fund to cover at least 3 months of expenses.")
            elif months_of_expenses < 3:
                insights.append(f"Your cash covers {months_of_expenses:.1f} months. Aim for 3-6 months.")
            else:
                insights.append(f"Strong emergency fund! {months_of_expenses:.1f} months of expenses covered.")

        # Net worth insight
        if net_worth > 10000:
            insights.append(f"Net worth: ${net_worth:,.0f}. You're building wealth!")
        elif net_worth > 0:
            insights.append(f"Positive net worth of ${net_worth:,.0f}. Keep building!")
        elif net_worth < 0:
            insights.append("Net worth is negative. Focus on debt reduction.")

        # Default if no insights
        if not insights:
            insights.append("Start tracking expenses and setting goals to build your financial future.")

        # Calculate sector overview (portfolio breakdown)
        # We'll show: Liquid Cash, Goal Savings, Debts (negative)
        overview = []
        total_assets = total_savings if total_savings > 0 else 1  # Avoid division by zero

        # Liquid cash sector
        if liquid_cash_estimate > 0:
            cash_percent = (liquid_cash_estimate / total_assets) * 100
            overview.append(SectorOverview(
                sector="Liquid Cash",
                portion_percent=round(cash_percent, 2)
            ))

        # Goal savings sector
        if committed_savings > 0:
            goal_percent = (committed_savings / total_assets) * 100
            overview.append(SectorOverview(
                sector="Goal Savings",
                portion_percent=round(goal_percent, 2)
            ))

        # Debt sector (shown as negative impact on net position)
        if total_debt > 0:
            # Calculate debt as percentage of total financial position (assets + debts)
            total_position = total_assets + total_debt
            debt_percent = (total_debt / total_position) * 100
            overview.append(SectorOverview(
                sector="Debt (liability)",
                portion_percent=round(debt_percent, 2)
            ))

        # Default when no data
        if not overview:
            overview.append(SectorOverview(sector="No data", portion_percent=100.0))

        # Build response
        dashboard = DashboardResponse(
            net_worth=round(net_worth, 2),
            not_invested_money=round(not_invested_money, 2),
            insights=insights,
            overview=overview
        )

        logger.info(f"Dashboard generated for user {user_id}: Net worth ${net_worth:.2f}")

        return dashboard

    except Exception as e:
        logger.error(f"Error generating dashboard: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate dashboard: {str(e)}"
        )
