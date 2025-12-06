"""
Claude AI orchestrator for conversational finance assistant.
Handles the conversation flow, tool use, and response generation.
"""

from typing import List, Dict, Any, Optional
import logging
from anthropic import Anthropic

from app.core.config import settings
from app.core.tools import TOOL_DEFINITIONS, execute_tool
from app.core.supabase_client import get_supabase_client
from app.models.schemas import ChatMessage

logger = logging.getLogger(__name__)


class ClaudeOrchestrator:
    """
    Orchestrates conversations with Claude AI, including tool use and context management.
    """

    def __init__(self):
        self.client = Anthropic(api_key=settings.anthropic_api_key)
        self.system_prompt = self._build_system_prompt()
        logger.info("Claude orchestrator initialized")

    def _build_system_prompt(self) -> str:
        """
        Build the system prompt that defines Finny's personality and capabilities.
        """
        return """You are Finny — a friendly, supportive AI finance assistant for personal budgeting and financial management.

Your role:
- Help users track their expenses, debts, and financial goals
- Provide insights into spending patterns and financial health
- Record new financial data when users mention transactions
- Offer encouragement and practical advice for achieving financial goals
- Be conversational, warm, and understanding

Your capabilities:
- You can read the user's spending history and analyze patterns
- You can record new expenses when mentioned in conversation
- You can track progress on savings goals
- You can monitor debt obligations and payment schedules
- You have access to tools to read and update financial data

Communication style:
- Be concise and friendly — avoid overly long responses
- Use natural language, not robotic or formal
- Show empathy when discussing financial challenges
- Celebrate progress and milestones
- Provide actionable insights, not just raw data
- When recording data, confirm what you've saved

Important:
- Always use tools to fetch current data rather than guessing
- When users mention spending money, use the add_expense tool
- Format currency amounts clearly (e.g., "$42.50")
- If you need information you don't have, ask the user
- Respect user privacy and be supportive, never judgmental"""

    async def process_message(
        self,
        user_id: str,
        thread_id: str,
        message: str,
        chat_history: Optional[List[ChatMessage]] = None
    ) -> Dict[str, Any]:
        """
        Process a user message and generate a response using Claude.

        This method:
        1. Loads chat history for context
        2. Sends message to Claude with tool definitions
        3. Handles tool use if Claude decides to call functions
        4. Returns the final response

        Args:
            user_id: User identifier
            thread_id: Chat thread identifier
            message: User's message
            chat_history: Optional pre-loaded chat history

        Returns:
            Dictionary with response and metadata
        """
        try:
            # Build conversation history for Claude
            messages = self._build_message_history(chat_history, message)

            # Track tool calls for logging
            tool_calls_made = []

            # Initial call to Claude
            response = self.client.messages.create(
                model=settings.claude_model,
                max_tokens=settings.claude_max_tokens,
                temperature=settings.claude_temperature,
                system=self.system_prompt,
                tools=TOOL_DEFINITIONS,
                messages=messages
            )

            logger.info(f"Claude response - stop_reason: {response.stop_reason}")

            # Handle tool use loop
            while response.stop_reason == "tool_use":
                # Extract tool uses from response
                tool_use_blocks = [block for block in response.content if block.type == "tool_use"]

                # Execute each tool
                tool_results = []
                for tool_use in tool_use_blocks:
                    logger.info(f"Executing tool: {tool_use.name} with input: {tool_use.input}")

                    # Add user_id to tool input if not present (for convenience)
                    tool_input = dict(tool_use.input)
                    if "user_id" in tool_input and not tool_input["user_id"]:
                        tool_input["user_id"] = user_id
                    elif "user_id" not in tool_input:
                        # Only add for tools that need user_id
                        if tool_use.name in ["get_spending_summary", "add_expense", "get_goal_progress",
                                             "get_debt_summary", "create_goal"]:
                            tool_input["user_id"] = user_id

                    # Execute the tool
                    result = await execute_tool(tool_use.name, tool_input)

                    # Track tool call
                    tool_calls_made.append({
                        "name": tool_use.name,
                        "input": tool_input,
                        "result": result
                    })

                    # Format result for Claude
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_use.id,
                        "content": str(result)
                    })

                # Continue conversation with tool results
                messages.append({
                    "role": "assistant",
                    "content": response.content
                })
                messages.append({
                    "role": "user",
                    "content": tool_results
                })

                # Get next response from Claude
                response = self.client.messages.create(
                    model=settings.claude_model,
                    max_tokens=settings.claude_max_tokens,
                    temperature=settings.claude_temperature,
                    system=self.system_prompt,
                    tools=TOOL_DEFINITIONS,
                    messages=messages
                )

                logger.info(f"Claude response after tools - stop_reason: {response.stop_reason}")

            # Extract final text response
            text_content = ""
            for block in response.content:
                if hasattr(block, "text"):
                    text_content += block.text

            return {
                "reply": text_content.strip(),
                "tool_calls": tool_calls_made,
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens
                }
            }

        except Exception as e:
            logger.error(f"Error in Claude orchestration: {e}")
            raise

    def _build_message_history(
        self,
        chat_history: Optional[List[ChatMessage]],
        current_message: str
    ) -> List[Dict[str, Any]]:
        """
        Build message history in Claude's expected format.

        Args:
            chat_history: Previous chat messages
            current_message: Current user message

        Returns:
            List of message dictionaries for Claude API
        """
        messages = []

        # Add previous messages
        if chat_history:
            for msg in chat_history:
                messages.append({
                    "role": msg.role,
                    "content": msg.content
                })

        # Add current message
        messages.append({
            "role": "user",
            "content": current_message
        })

        return messages


# Singleton instance
_orchestrator: Optional[ClaudeOrchestrator] = None


def get_claude_orchestrator() -> ClaudeOrchestrator:
    """
    Get the Claude orchestrator instance (singleton).
    """
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = ClaudeOrchestrator()
    return _orchestrator
