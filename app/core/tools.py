"""
Tool definitions and implementations for AI function calling.
Each tool represents an action the AI assistant can perform.
"""

from datetime import datetime
from typing import Dict, Any, Optional
import logging

from app.core.supabase_client import get_supabase_client
from app.models.utils import parse_period

logger = logging.getLogger(__name__)


# ============================================================================
# Tool Definitions (for OpenAI API)
# ============================================================================

TOOL_DEFINITIONS = [
    {
        "name": "get_spending_summary",
        "description": "Get a summary of the user's spending for a specific time period. Returns total spent and breakdown by category. User ID is automatically injected.",
        "input_schema": {
            "type": "object",
            "properties": {
                "period": {
                    "type": "string",
                    "description": "Time period to analyze. Options: 'last_7d', 'last_14d', 'last_30d', 'this_month', 'last_month', 'this_year'",
                    "enum": ["last_7d", "last_14d", "last_30d", "this_month", "last_month", "this_year"]
                }
            },
            "required": ["period"]
        }
    },
    {
        "name": "add_expense",
        "description": "Record a new expense for the user. Use this when the user mentions spending money or buying something. User ID is automatically injected.",
        "input_schema": {
            "type": "object",
            "properties": {
                "amount": {
                    "type": "number",
                    "description": "The amount spent (positive number)"
                },
                "category": {
                    "type": "string",
                    "description": "Expense category",
                    "enum": ["groceries", "dining", "transportation", "utilities", "entertainment", "healthcare", "shopping", "rent", "other"]
                },
                "note": {
                    "type": "string",
                    "description": "Optional note or description of the expense"
                }
            },
            "required": ["amount", "category"]
        }
    },
    {
        "name": "get_goal_progress",
        "description": "Get the user's financial goals and their progress towards each goal. User ID is automatically injected.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "get_debt_summary",
        "description": "Get a summary of the user's debts, including total owed and monthly payment obligations. User ID is automatically injected.",
        "input_schema": {
            "type": "object",
            "properties": {
                "month": {
                    "type": "string",
                    "description": "Optional month in YYYY-MM format (defaults to current month)"
                }
            },
            "required": []
        }
    },
    {
        "name": "create_goal",
        "description": "Create a new financial goal for the user. Use when user wants to save for something. User ID is automatically injected.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the goal (e.g., 'Emergency Fund', 'Vacation')"
                },
                "target_amount": {
                    "type": "number",
                    "description": "Target amount to save"
                },
                "current_amount": {
                    "type": "number",
                    "description": "Current saved amount (defaults to 0)"
                }
            },
            "required": ["name", "target_amount"]
        }
    },
    {
        "name": "update_goal_progress",
        "description": "Update the current saved amount for an existing goal.",
        "input_schema": {
            "type": "object",
            "properties": {
                "goal_id": {
                    "type": "string",
                    "description": "The goal's unique identifier"
                },
                "current_amount": {
                    "type": "number",
                    "description": "New current saved amount"
                }
            },
            "required": ["goal_id", "current_amount"]
        }
    },
    {
        "name": "add_debt",
        "description": "Record a new debt for the user. Use when user mentions owing money or having a loan. User ID is automatically injected.",
        "input_schema": {
            "type": "object",
            "properties": {
                "creditor": {
                    "type": "string",
                    "description": "Name of creditor (e.g., 'Credit Card', 'Student Loan', 'Car Loan')"
                },
                "total_amount": {
                    "type": "number",
                    "description": "Total original debt amount"
                },
                "remaining_amount": {
                    "type": "number",
                    "description": "Current amount still owed"
                },
                "monthly_payment": {
                    "type": "number",
                    "description": "Monthly payment amount"
                },
                "due_date": {
                    "type": "integer",
                    "description": "Day of month payment is due (1-31)"
                }
            },
            "required": ["creditor", "total_amount", "remaining_amount", "monthly_payment", "due_date"]
        }
    }
]


# ============================================================================
# Tool Implementations
# ============================================================================

async def execute_tool(tool_name: str, tool_input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute a tool by name with the given input parameters.

    Args:
        tool_name: Name of the tool to execute
        tool_input: Dictionary of input parameters

    Returns:
        Dictionary with execution result
    """
    db = get_supabase_client()

    try:
        if tool_name == "get_spending_summary":
            user_id = tool_input["user_id"]
            period = tool_input["period"]

            start_date, end_date = parse_period(period)
            summary = await db.get_spending_summary(user_id, start_date, end_date)

            # Format response for AI
            total = summary.total
            by_category = summary.by_category

            # Calculate percentages
            category_breakdown = []
            for category, amount in sorted(by_category.items(), key=lambda x: x[1], reverse=True):
                percentage = (amount / total * 100) if total > 0 else 0
                category_breakdown.append(f"{category}: ${amount:.2f} ({percentage:.0f}%)")

            return {
                "success": True,
                "data": {
                    "total": total,
                    "period": summary.period,
                    "by_category": summary.by_category,
                    "transaction_count": summary.transaction_count,
                    "formatted_summary": f"Total: ${total:.2f} across {summary.transaction_count} transactions. " +
                                        (f"Breakdown: {', '.join(category_breakdown[:3])}" if category_breakdown else "")
                }
            }

        elif tool_name == "add_expense":
            user_id = tool_input["user_id"]
            amount = tool_input["amount"]
            category = tool_input["category"]
            note = tool_input.get("note")

            expense = await db.add_expense(user_id, amount, category, note)

            return {
                "success": True,
                "data": {
                    "expense_id": expense.get("id"),
                    "amount": amount,
                    "category": category,
                    "message": f"Recorded ${amount:.2f} expense in {category}" +
                              (f": {note}" if note else "")
                }
            }

        elif tool_name == "get_goal_progress":
            user_id = tool_input["user_id"]
            progress = await db.get_goal_progress(user_id)

            goals_summary = []
            for goal in progress.goals:
                goals_summary.append({
                    "name": goal.name,
                    "progress": f"${goal.current_amount:.2f} / ${goal.target_amount:.2f}",
                    "percentage": f"{goal.progress_percentage:.0f}%",
                    "status": goal.status
                })

            return {
                "success": True,
                "data": {
                    "total_goals": progress.total_goals,
                    "completed_goals": progress.completed_goals,
                    "goals": goals_summary
                }
            }

        elif tool_name == "get_debt_summary":
            user_id = tool_input["user_id"]
            month = tool_input.get("month")

            summary = await db.get_debt_summary(user_id, month)

            debts_list = []
            for debt in summary.debts:
                debts_list.append({
                    "creditor": debt.creditor,
                    "remaining": f"${debt.remaining_amount:.2f}",
                    "monthly_payment": f"${debt.monthly_payment:.2f}",
                    "due_date": debt.due_date
                })

            return {
                "success": True,
                "data": {
                    "total_debt": summary.total_debt,
                    "monthly_obligations": summary.monthly_obligations,
                    "debts": debts_list,
                    "formatted_summary": f"Total debt: ${summary.total_debt:.2f}. " +
                                        f"Monthly payments: ${summary.monthly_obligations:.2f}"
                }
            }

        elif tool_name == "create_goal":
            user_id = tool_input["user_id"]
            name = tool_input["name"]
            target_amount = tool_input["target_amount"]
            current_amount = tool_input.get("current_amount", 0.0)

            goal = await db.create_goal(user_id, name, target_amount, current_amount)

            return {
                "success": True,
                "data": {
                    "goal_id": goal.get("id"),
                    "name": name,
                    "target": target_amount,
                    "message": f"Created goal '{name}' with target of ${target_amount:.2f}"
                }
            }

        elif tool_name == "update_goal_progress":
            goal_id = tool_input["goal_id"]
            current_amount = tool_input["current_amount"]

            goal = await db.update_goal_progress(goal_id, current_amount)

            return {
                "success": True,
                "data": {
                    "goal_id": goal_id,
                    "current_amount": current_amount,
                    "message": f"Updated goal progress to ${current_amount:.2f}"
                }
            }

        elif tool_name == "add_debt":
            user_id = tool_input["user_id"]
            creditor = tool_input["creditor"]
            total_amount = tool_input["total_amount"]
            remaining_amount = tool_input["remaining_amount"]
            monthly_payment = tool_input["monthly_payment"]
            due_date = tool_input["due_date"]

            debt = await db.add_debt(user_id, creditor, total_amount, remaining_amount, monthly_payment, due_date)

            return {
                "success": True,
                "data": {
                    "debt_id": debt.get("id"),
                    "creditor": creditor,
                    "remaining": remaining_amount,
                    "monthly_payment": monthly_payment,
                    "message": f"Recorded debt to {creditor}: ${remaining_amount:.2f} remaining, ${monthly_payment:.2f}/month"
                }
            }

        else:
            return {
                "success": False,
                "error": f"Unknown tool: {tool_name}"
            }

    except Exception as e:
        logger.error(f"Error executing tool {tool_name}: {e}")
        return {
            "success": False,
            "error": str(e)
        }
