"""
Supabase client and database helper functions.
Provides a singleton client and methods to interact with the database.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from supabase import create_client, Client
from functools import lru_cache
import logging

from app.core.config import settings
from app.models.schemas import (
    Expense,
    SpendingSummary,
    Goal,
    GoalProgress,
    Debt,
    DebtSummary,
    ChatMessage,
)
from app.models.utils import (
    parse_period,
    calculate_progress_percentage,
    generate_thread_id,
    generate_message_id,
)

logger = logging.getLogger(__name__)


class SupabaseClient:
    """
    Singleton Supabase client with helper methods for database operations.
    """

    def __init__(self):
        self.client: Client = create_client(
            settings.supabase_url,
            settings.supabase_key
        )
        logger.info("Supabase client initialized")

    # ========================================================================
    # Expense Operations
    # ========================================================================

    async def add_expense(
        self,
        user_id: str,
        amount: float,
        category: str,
        note: Optional[str] = None,
        timestamp: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Add a new expense record to the database.

        Args:
            user_id: User identifier
            amount: Expense amount
            category: Expense category
            note: Optional note/description
            timestamp: Optional timestamp (defaults to now)

        Returns:
            Created expense record
        """
        if timestamp is None:
            timestamp = datetime.utcnow()

        expense_data = {
            "user_id": user_id,
            "amount": amount,
            "category": category,
            "note": note,
            "timestamp": timestamp.isoformat(),
        }

        try:
            response = self.client.table("expenses").insert(expense_data).execute()
            logger.info(f"Added expense for user {user_id}: ${amount} ({category})")
            return response.data[0] if response.data else {}
        except Exception as e:
            logger.error(f"Error adding expense: {e}")
            raise

    async def get_expenses(
        self,
        user_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        category: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Retrieve expenses for a user with optional filters.

        Args:
            user_id: User identifier
            start_date: Optional start date filter
            end_date: Optional end date filter
            category: Optional category filter
            limit: Maximum number of records to return

        Returns:
            List of expense records
        """
        try:
            query = self.client.table("expenses").select("*").eq("user_id", user_id)

            if start_date:
                query = query.gte("timestamp", start_date.isoformat())
            if end_date:
                query = query.lte("timestamp", end_date.isoformat())
            if category:
                query = query.eq("category", category)

            query = query.order("timestamp", desc=True).limit(limit)
            response = query.execute()

            return response.data
        except Exception as e:
            logger.error(f"Error fetching expenses: {e}")
            raise

    async def get_spending_summary(
        self,
        user_id: str,
        start_date: datetime,
        end_date: datetime
    ) -> SpendingSummary:
        """
        Get spending summary for a user within a date range.

        Args:
            user_id: User identifier
            start_date: Start date
            end_date: End date

        Returns:
            SpendingSummary object with totals and breakdown by category
        """
        try:
            expenses = await self.get_expenses(
                user_id=user_id,
                start_date=start_date,
                end_date=end_date,
                limit=1000
            )

            total = sum(exp["amount"] for exp in expenses)
            by_category: Dict[str, float] = {}

            for exp in expenses:
                category = exp["category"]
                by_category[category] = by_category.get(category, 0.0) + exp["amount"]

            # Calculate period label
            period = f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"

            return SpendingSummary(
                user_id=user_id,
                period=period,
                total=total,
                by_category=by_category,
                transaction_count=len(expenses)
            )
        except Exception as e:
            logger.error(f"Error getting spending summary: {e}")
            raise

    # ========================================================================
    # Goal Operations
    # ========================================================================

    async def create_goal(
        self,
        user_id: str,
        name: str,
        target_amount: float,
        current_amount: float = 0.0,
        deadline: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Create a new financial goal.

        Args:
            user_id: User identifier
            name: Goal name
            target_amount: Target amount to save
            current_amount: Current saved amount
            deadline: Optional deadline

        Returns:
            Created goal record
        """
        goal_data = {
            "user_id": user_id,
            "name": name,
            "target_amount": target_amount,
            "current_amount": current_amount,
            "status": "active",
            "deadline": deadline.isoformat() if deadline else None,
        }

        try:
            response = self.client.table("goals").insert(goal_data).execute()
            logger.info(f"Created goal for user {user_id}: {name}")
            return response.data[0] if response.data else {}
        except Exception as e:
            logger.error(f"Error creating goal: {e}")
            raise

    async def get_goal_progress(self, user_id: str) -> GoalProgress:
        """
        Get progress on all goals for a user.

        Args:
            user_id: User identifier

        Returns:
            GoalProgress object with all goals and summary stats
        """
        try:
            response = self.client.table("goals").select("*").eq("user_id", user_id).execute()

            goals = []
            completed_count = 0

            for goal_data in response.data:
                progress_pct = calculate_progress_percentage(
                    goal_data["current_amount"],
                    goal_data["target_amount"]
                )

                goal = Goal(
                    id=goal_data["id"],
                    user_id=goal_data["user_id"],
                    name=goal_data["name"],
                    target_amount=goal_data["target_amount"],
                    current_amount=goal_data["current_amount"],
                    progress_percentage=progress_pct,
                    status=goal_data["status"],
                    deadline=goal_data.get("deadline"),
                    created_at=goal_data["created_at"]
                )
                goals.append(goal)

                if goal_data["status"] == "completed":
                    completed_count += 1

            return GoalProgress(
                user_id=user_id,
                goals=goals,
                total_goals=len(goals),
                completed_goals=completed_count
            )
        except Exception as e:
            logger.error(f"Error getting goal progress: {e}")
            raise

    async def update_goal_progress(
        self,
        goal_id: str,
        current_amount: float
    ) -> Dict[str, Any]:
        """
        Update the current amount for a goal.

        Args:
            goal_id: Goal identifier
            current_amount: New current amount

        Returns:
            Updated goal record
        """
        try:
            response = (
                self.client.table("goals")
                .update({"current_amount": current_amount})
                .eq("id", goal_id)
                .execute()
            )
            logger.info(f"Updated goal {goal_id} progress to ${current_amount}")
            return response.data[0] if response.data else {}
        except Exception as e:
            logger.error(f"Error updating goal: {e}")
            raise

    # ========================================================================
    # Debt Operations
    # ========================================================================

    async def add_debt(
        self,
        user_id: str,
        creditor: str,
        total_amount: float,
        remaining_amount: float,
        monthly_payment: float,
        due_date: int
    ) -> Dict[str, Any]:
        """
        Add a new debt record.

        Args:
            user_id: User identifier
            creditor: Creditor name
            total_amount: Total debt amount
            remaining_amount: Remaining amount owed
            monthly_payment: Monthly payment amount
            due_date: Day of month payment is due (1-31)

        Returns:
            Created debt record
        """
        debt_data = {
            "user_id": user_id,
            "creditor": creditor,
            "total_amount": total_amount,
            "remaining_amount": remaining_amount,
            "monthly_payment": monthly_payment,
            "due_date": due_date,
        }

        try:
            response = self.client.table("debts").insert(debt_data).execute()
            logger.info(f"Added debt for user {user_id}: {creditor} - ${remaining_amount}")
            return response.data[0] if response.data else {}
        except Exception as e:
            logger.error(f"Error adding debt: {e}")
            raise

    async def get_debt_summary(self, user_id: str, month: Optional[str] = None) -> DebtSummary:
        """
        Get debt summary for a user.

        Args:
            user_id: User identifier
            month: Optional month string (e.g., "2025-01")

        Returns:
            DebtSummary with all debts and totals
        """
        try:
            response = self.client.table("debts").select("*").eq("user_id", user_id).execute()

            debts = [
                Debt(
                    id=debt["id"],
                    user_id=debt["user_id"],
                    creditor=debt["creditor"],
                    total_amount=debt["total_amount"],
                    remaining_amount=debt["remaining_amount"],
                    monthly_payment=debt["monthly_payment"],
                    due_date=debt["due_date"],
                    created_at=debt["created_at"]
                )
                for debt in response.data
            ]

            total_debt = sum(debt.remaining_amount for debt in debts)
            monthly_obligations = sum(debt.monthly_payment for debt in debts)

            if month is None:
                month = datetime.utcnow().strftime("%Y-%m")

            return DebtSummary(
                user_id=user_id,
                month=month,
                total_debt=total_debt,
                monthly_obligations=monthly_obligations,
                debts=debts
            )
        except Exception as e:
            logger.error(f"Error getting debt summary: {e}")
            raise

    # ========================================================================
    # Chat Operations
    # ========================================================================

    async def create_chat_thread(self, user_id: str) -> str:
        """
        Create a new chat thread for a user.

        Args:
            user_id: User identifier

        Returns:
            Thread ID
        """
        thread_id = generate_thread_id()
        thread_data = {
            "id": thread_id,
            "user_id": user_id,
        }

        try:
            self.client.table("chat_threads").insert(thread_data).execute()
            logger.info(f"Created chat thread {thread_id} for user {user_id}")
            return thread_id
        except Exception as e:
            logger.error(f"Error creating chat thread: {e}")
            raise

    async def add_chat_message(
        self,
        thread_id: str,
        role: str,
        content: str,
        tool_calls: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Add a message to a chat thread.

        Args:
            thread_id: Thread identifier
            role: Message role ('user' or 'assistant')
            content: Message content
            tool_calls: Optional list of tool calls made

        Returns:
            Created message record
        """
        message_data = {
            "thread_id": thread_id,
            "role": role,
            "content": content,
            "tool_calls": tool_calls,
        }

        try:
            response = self.client.table("chat_messages").insert(message_data).execute()
            logger.info(f"Added {role} message to thread {thread_id}")
            return response.data[0] if response.data else {}
        except Exception as e:
            logger.error(f"Error adding chat message: {e}")
            raise

    async def get_chat_history(
        self,
        thread_id: str,
        limit: int = 20
    ) -> List[ChatMessage]:
        """
        Retrieve chat history for a thread.

        Args:
            thread_id: Thread identifier
            limit: Maximum number of messages to retrieve

        Returns:
            List of ChatMessage objects (ordered oldest to newest)
        """
        try:
            response = (
                self.client.table("chat_messages")
                .select("*")
                .eq("thread_id", thread_id)
                .order("timestamp", desc=False)
                .limit(limit)
                .execute()
            )

            messages = [
                ChatMessage(
                    id=msg["id"],
                    thread_id=msg["thread_id"],
                    role=msg["role"],
                    content=msg["content"],
                    timestamp=msg["timestamp"],
                    tool_calls=msg.get("tool_calls")
                )
                for msg in response.data
            ]

            return messages
        except Exception as e:
            logger.error(f"Error fetching chat history: {e}")
            raise


@lru_cache()
def get_supabase_client() -> SupabaseClient:
    """
    Get cached Supabase client instance (singleton pattern).
    """
    return SupabaseClient()


# Export convenience instance
db = get_supabase_client()
