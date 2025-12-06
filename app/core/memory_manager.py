"""
Memory Manager for the smart financial coach.
Handles both active (short-term) and passive (long-term vectorized) memory.
"""

import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from openai import OpenAI

from app.core.config import settings
from app.core.supabase_client import get_supabase_client
from app.core.prompts import MEMORY_WRITER_PROMPT, THREAD_SUMMARIZER_PROMPT

logger = logging.getLogger(__name__)


class MemoryManager:
    """
    Manages conversation memory including:
    - Active memory (recent messages, thread summary, financial snapshot)
    - Passive memory (vectorized long-term facts about user)
    """

    def __init__(self):
        self.db = get_supabase_client()
        self.openai_client = OpenAI(api_key=settings.openai_api_key)
        logger.info("Memory manager initialized")

    # ========================================================================
    # Active Memory (Short-term Context)
    # ========================================================================

    async def build_active_memory(
        self,
        user_id: str,
        thread_id: str,
        current_message: str
    ) -> Dict[str, Any]:
        """
        Build active memory context for the current conversation.

        Returns:
            Dictionary with thread_summary, recent_messages, and financial_snapshot
        """
        try:
            # Get thread summary
            thread_summary = await self._get_thread_summary(thread_id)

            # Get recent messages (last 10-20)
            recent_messages = await self.db.get_chat_history(thread_id, limit=20)

            # Get financial snapshot
            financial_snapshot = await self._build_financial_snapshot(user_id)

            return {
                "thread_summary": thread_summary,
                "recent_messages": recent_messages,
                "financial_snapshot": financial_snapshot,
                "message_count": len(recent_messages)
            }

        except Exception as e:
            logger.error(f"Error building active memory: {e}")
            return {
                "thread_summary": "",
                "recent_messages": [],
                "financial_snapshot": {},
                "message_count": 0
            }

    async def _get_thread_summary(self, thread_id: str) -> str:
        """Get the current summary for a thread."""
        try:
            response = (
                self.db.client.table("chat_threads")
                .select("summary")
                .eq("id", thread_id)
                .execute()
            )

            if response.data and response.data[0].get("summary"):
                return response.data[0]["summary"]

            return ""

        except Exception as e:
            logger.error(f"Error getting thread summary: {e}")
            return ""

    async def _build_financial_snapshot(self, user_id: str) -> Dict[str, Any]:
        """
        Build a current financial snapshot for the user.
        This provides quick context without requiring multiple tool calls.
        """
        try:
            snapshot = {}

            # Get active goals count and total savings
            goals_response = (
                self.db.client.table("goals")
                .select("*")
                .eq("user_id", user_id)
                .eq("status", "active")
                .execute()
            )

            if goals_response.data:
                snapshot["active_goals"] = len(goals_response.data)
                snapshot["total_savings"] = sum(
                    g.get("current_amount", 0) for g in goals_response.data
                )
                snapshot["savings_target"] = sum(
                    g.get("target_amount", 0) for g in goals_response.data
                )
            else:
                snapshot["active_goals"] = 0
                snapshot["total_savings"] = 0.0
                snapshot["savings_target"] = 0.0

            # Get total debt and monthly obligations
            debts_response = (
                self.db.client.table("debts")
                .select("*")
                .eq("user_id", user_id)
                .execute()
            )

            if debts_response.data:
                snapshot["total_debt"] = sum(
                    d.get("remaining_amount", 0) for d in debts_response.data
                )
                snapshot["monthly_debt_payments"] = sum(
                    d.get("monthly_payment", 0) for d in debts_response.data
                )
            else:
                snapshot["total_debt"] = 0.0
                snapshot["monthly_debt_payments"] = 0.0

            # Get recent spending (last 30 days)
            from datetime import timedelta
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)

            expenses_response = (
                self.db.client.table("expenses")
                .select("*")
                .eq("user_id", user_id)
                .gte("timestamp", thirty_days_ago.isoformat())
                .execute()
            )

            if expenses_response.data:
                snapshot["monthly_spending"] = sum(
                    e.get("amount", 0) for e in expenses_response.data
                )

                # Top spending categories
                category_totals = {}
                for exp in expenses_response.data:
                    cat = exp.get("category", "other")
                    category_totals[cat] = category_totals.get(cat, 0) + exp.get("amount", 0)

                snapshot["top_categories"] = sorted(
                    category_totals.items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:3]
            else:
                snapshot["monthly_spending"] = 0.0
                snapshot["top_categories"] = []

            return snapshot

        except Exception as e:
            logger.error(f"Error building financial snapshot: {e}")
            return {}

    # ========================================================================
    # Passive Memory (Long-term Vectorized Memory)
    # ========================================================================

    async def retrieve_relevant_memories(
        self,
        user_id: str,
        query: str,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant long-term memories using vector similarity search.

        Args:
            user_id: User identifier
            query: Query text to find relevant memories
            limit: Maximum number of memories to return

        Returns:
            List of relevant memory records
        """
        try:
            # Generate embedding for query
            embedding = await self._generate_embedding(query)

            # Vector similarity search using pgvector
            # Note: Supabase Python client may not support vector search directly yet,
            # so we use RPC call
            response = self.db.client.rpc(
                "match_user_memories",
                {
                    "query_embedding": embedding,
                    "match_user_id": user_id,
                    "match_count": limit
                }
            ).execute()

            memories = response.data if response.data else []

            # Update access tracking for retrieved memories
            for memory in memories:
                await self._update_memory_access(memory["id"])

            return memories

        except Exception as e:
            logger.error(f"Error retrieving memories: {e}")
            # Fallback: get most recent memories
            try:
                fallback = (
                    self.db.client.table("user_memories")
                    .select("*")
                    .eq("user_id", user_id)
                    .order("importance", desc=True)
                    .limit(limit)
                    .execute()
                )
                return fallback.data if fallback.data else []
            except:
                return []

    async def write_memories(
        self,
        user_id: str,
        conversation_context: str
    ) -> List[Dict[str, Any]]:
        """
        Extract and write new long-term memories from conversation.

        Args:
            user_id: User identifier
            conversation_context: Recent conversation to analyze

        Returns:
            List of newly created memories
        """
        try:
            # Use OpenAI to extract memories
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": MEMORY_WRITER_PROMPT},
                    {"role": "user", "content": f"Extract memories from this conversation:\n\n{conversation_context}"}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )

            # Parse extracted memories
            content = response.choices[0].message.content
            result = json.loads(content)

            # Handle both array and object with 'memories' key
            if isinstance(result, list):
                memories_to_create = result
            elif isinstance(result, dict) and "memories" in result:
                memories_to_create = result["memories"]
            else:
                memories_to_create = []

            # Create memory records with embeddings
            created_memories = []
            for memory_data in memories_to_create:
                memory_text = memory_data.get("memory_text", "")
                if not memory_text:
                    continue

                # Generate embedding
                embedding = await self._generate_embedding(memory_text)

                # Insert into database
                memory_record = {
                    "user_id": user_id,
                    "memory_text": memory_text,
                    "embedding": embedding,
                    "memory_type": memory_data.get("memory_type", "general"),
                    "importance": memory_data.get("importance", 0.5)
                }

                insert_response = (
                    self.db.client.table("user_memories")
                    .insert(memory_record)
                    .execute()
                )

                if insert_response.data:
                    created_memories.append(insert_response.data[0])

            logger.info(f"Created {len(created_memories)} new memories for user {user_id}")
            return created_memories

        except Exception as e:
            logger.error(f"Error writing memories: {e}")
            return []

    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding vector for text using OpenAI."""
        try:
            response = self.openai_client.embeddings.create(
                model="text-embedding-ada-002",
                input=text
            )
            return response.data[0].embedding

        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            # Return zero vector as fallback
            return [0.0] * 1536

    async def _update_memory_access(self, memory_id: str):
        """Update access tracking for a memory."""
        try:
            self.db.client.table("user_memories").update({
                "last_accessed_at": datetime.utcnow().isoformat(),
            }).eq("id", memory_id).execute()

            # Note: access_count increment is handled by trigger in database

        except Exception as e:
            logger.error(f"Error updating memory access: {e}")

    # ========================================================================
    # Thread Summary Updates
    # ========================================================================

    async def update_thread_summary(
        self,
        thread_id: str,
        new_messages: List[Dict[str, Any]],
        current_summary: str = ""
    ) -> str:
        """
        Update thread summary based on new messages.

        Args:
            thread_id: Thread identifier
            new_messages: New messages to incorporate
            current_summary: Existing summary to update

        Returns:
            Updated summary text
        """
        try:
            # Format new messages for summarization
            messages_text = "\n".join([
                f"{msg['role']}: {msg['content']}"
                for msg in new_messages
            ])

            # Build prompt
            prompt = f"""Previous Summary:
{current_summary if current_summary else "(No previous summary)"}

New Messages:
{messages_text}

Updated Summary:"""

            # Generate updated summary
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": THREAD_SUMMARIZER_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=300
            )

            updated_summary = response.choices[0].message.content.strip()

            # Save to database
            self.db.client.table("chat_threads").update({
                "summary": updated_summary,
                "updated_at": datetime.utcnow().isoformat()
            }).eq("id", thread_id).execute()

            logger.info(f"Updated summary for thread {thread_id}")
            return updated_summary

        except Exception as e:
            logger.error(f"Error updating thread summary: {e}")
            return current_summary

    # ========================================================================
    # Context Formatting for LLM
    # ========================================================================

    def format_context_for_llm(
        self,
        active_memory: Dict[str, Any],
        passive_memories: List[Dict[str, Any]]
    ) -> str:
        """
        Format memory context into a clean string for LLM system prompt.

        Args:
            active_memory: Active memory dict with summary, snapshot, etc.
            passive_memories: List of relevant long-term memories

        Returns:
            Formatted context string
        """
        context_parts = []

        # Thread summary
        if active_memory.get("thread_summary"):
            context_parts.append(f"**Conversation Context:**\n{active_memory['thread_summary']}\n")

        # Financial snapshot
        snapshot = active_memory.get("financial_snapshot", {})
        if snapshot:
            snapshot_text = f"""**Current Financial State:**
- Active goals: {snapshot.get('active_goals', 0)}
- Total savings: ${snapshot.get('total_savings', 0):.2f} / ${snapshot.get('savings_target', 0):.2f}
- Total debt: ${snapshot.get('total_debt', 0):.2f}
- Monthly debt payments: ${snapshot.get('monthly_debt_payments', 0):.2f}
- Monthly spending (last 30d): ${snapshot.get('monthly_spending', 0):.2f}"""

            if snapshot.get('top_categories'):
                cats = ", ".join([f"{cat}: ${amt:.2f}" for cat, amt in snapshot['top_categories']])
                snapshot_text += f"\n- Top spending: {cats}"

            context_parts.append(snapshot_text + "\n")

        # Long-term memories
        if passive_memories:
            memories_text = "**What I know about you:**\n"
            for mem in passive_memories:
                memories_text += f"- {mem.get('memory_text', '')}\n"
            context_parts.append(memories_text)

        return "\n".join(context_parts)


# Singleton instance
_memory_manager: Optional[MemoryManager] = None


def get_memory_manager() -> MemoryManager:
    """Get the memory manager instance (singleton)."""
    global _memory_manager
    if _memory_manager is None:
        _memory_manager = MemoryManager()
    return _memory_manager
