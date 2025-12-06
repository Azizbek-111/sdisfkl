"""
Smart Financial Coach Orchestrator
Implements proactive, context-aware conversation with memory management.
Uses OpenAI GPT models.
"""

import logging
import json
from typing import List, Dict, Any, Optional
from openai import OpenAI

from app.core.config import settings
from app.core.tools import TOOL_DEFINITIONS, execute_tool
from app.core.supabase_client import get_supabase_client
from app.core.memory_manager import get_memory_manager
from app.core.prompts import FINANCIAL_COACH_PROMPT
from app.models.schemas import ChatMessage

logger = logging.getLogger(__name__)


class SmartOrchestrator:
    """
    Proactive financial coaching orchestrator with advanced memory management.

    Implements the 11-step pipeline:
    1. Resolve thread (create if needed)
    2. Save user message
    3. Build active memory context
    4. Retrieve passive memories (vector search)
    5. Build LLM prompt with full context
    6. LLM selects and executes tools
    7. LLM generates final reply
    8. Save assistant reply
    9. Update thread summary
    10. Extract and save new memories
    11. Return response
    """

    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.db = get_supabase_client()
        self.memory_manager = get_memory_manager()
        logger.info("Smart orchestrator initialized")

    async def process_message(
        self,
        user_id: str,
        thread_id: str,
        message: str,
        chat_history: Optional[List[ChatMessage]] = None
    ) -> Dict[str, Any]:
        """
        Process user message through the complete 11-step pipeline.

        Args:
            user_id: User identifier
            thread_id: Thread identifier (already resolved)
            message: User's message
            chat_history: Optional pre-loaded chat history

        Returns:
            Dictionary with reply, tool_calls, and metadata
        """
        try:
            # Step 3: Build active memory context
            logger.info("Step 3: Building active memory context")
            active_memory = await self.memory_manager.build_active_memory(
                user_id=user_id,
                thread_id=thread_id,
                current_message=message
            )

            # Step 4: Retrieve passive memories (vector search)
            logger.info("Step 4: Retrieving relevant long-term memories")
            passive_memories = await self.memory_manager.retrieve_relevant_memories(
                user_id=user_id,
                query=message,
                limit=5
            )

            # Step 5: Build LLM prompt with full context
            logger.info("Step 5: Building enriched system prompt")
            enriched_prompt = self._build_enriched_prompt(
                active_memory=active_memory,
                passive_memories=passive_memories
            )

            # Build message history
            messages = self._build_message_history(chat_history, message, enriched_prompt)

            # Convert tool definitions to OpenAI format
            openai_tools = self._convert_tools_to_openai_format(TOOL_DEFINITIONS)

            # Track tool calls
            tool_calls_made = []

            # Step 6: LLM call with tool selection
            logger.info("Step 6: Calling LLM with tool capabilities")
            response = self.client.chat.completions.create(
                model=settings.openai_model,
                messages=messages,
                tools=openai_tools,
                tool_choice="auto",
                max_completion_tokens=settings.openai_max_tokens
            )

            assistant_message = response.choices[0].message
            logger.info(f"LLM response - finish_reason: {response.choices[0].finish_reason}")

            # Handle tool calls if any
            while assistant_message.tool_calls:
                # Add assistant message with tool calls to history
                messages.append({
                    "role": "assistant",
                    "content": assistant_message.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments
                            }
                        }
                        for tc in assistant_message.tool_calls
                    ]
                })

                # Execute each tool call
                for tool_call in assistant_message.tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)

                    logger.info(f"Executing tool: {function_name}")

                    # Always inject/override user_id for security and correctness
                    if function_name in ["get_spending_summary", "add_expense",
                                         "get_goal_progress", "get_debt_summary",
                                         "create_goal", "add_debt"]:
                        function_args["user_id"] = user_id

                    # Execute tool
                    result = await execute_tool(function_name, function_args)

                    # Track tool call
                    tool_calls_made.append({
                        "name": function_name,
                        "input": function_args,
                        "result": result
                    })

                    # Add tool result to messages
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": function_name,
                        "content": json.dumps(result)
                    })

                # Get next response from LLM
                response = self.client.chat.completions.create(
                    model=settings.openai_model,
                    messages=messages,
                    tools=openai_tools,
                    tool_choice="auto",
                    max_completion_tokens=settings.openai_max_tokens
                )

                assistant_message = response.choices[0].message
                logger.info(f"LLM response after tools - finish_reason: {response.choices[0].finish_reason}")

            # Step 7: Extract final text response
            final_reply = assistant_message.content or ""

            # Clean up output formatting
            final_reply = self._clean_output(final_reply)

            # Step 9: Update thread summary (async, don't wait)
            logger.info("Step 9: Updating thread summary")
            try:
                current_summary = active_memory.get("thread_summary", "")
                new_messages = [
                    {"role": "user", "content": message},
                    {"role": "assistant", "content": final_reply}
                ]
                await self.memory_manager.update_thread_summary(
                    thread_id=thread_id,
                    new_messages=new_messages,
                    current_summary=current_summary
                )
            except Exception as e:
                logger.warning(f"Failed to update thread summary: {e}")

            # Step 10: Extract and save new memories (async, don't wait)
            logger.info("Step 10: Extracting new long-term memories")
            try:
                conversation_context = f"""User: {message}
Assistant: {final_reply}

Recent context: {active_memory.get('thread_summary', '')}"""

                await self.memory_manager.write_memories(
                    user_id=user_id,
                    conversation_context=conversation_context
                )
            except Exception as e:
                logger.warning(f"Failed to extract memories: {e}")

            # Step 11: Return response
            return {
                "reply": final_reply,
                "tool_calls": tool_calls_made,
                "usage": {
                    "input_tokens": response.usage.prompt_tokens,
                    "output_tokens": response.usage.completion_tokens
                }
            }

        except Exception as e:
            logger.error(f"Error in smart orchestration: {e}")
            raise

    def _build_enriched_prompt(
        self,
        active_memory: Dict[str, Any],
        passive_memories: List[Dict[str, Any]]
    ) -> str:
        """
        Build enriched system prompt with memory context.

        Args:
            active_memory: Active memory dict
            passive_memories: List of relevant memories

        Returns:
            Complete system prompt string
        """
        # Format memory context
        memory_context = self.memory_manager.format_context_for_llm(
            active_memory=active_memory,
            passive_memories=passive_memories
        )

        # Combine base prompt with context
        if memory_context:
            enriched = f"""{FINANCIAL_COACH_PROMPT}

---

CURRENT CONTEXT:

{memory_context}

Use this context to provide personalized, relevant assistance. Refer to the user's financial state and past preferences naturally in conversation."""
        else:
            enriched = FINANCIAL_COACH_PROMPT

        return enriched

    def _build_message_history(
        self,
        chat_history: Optional[List[ChatMessage]],
        current_message: str,
        system_prompt: str
    ) -> List[Dict[str, Any]]:
        """
        Build message history in OpenAI's expected format.

        Args:
            chat_history: Previous chat messages
            current_message: Current user message
            system_prompt: System prompt to use

        Returns:
            List of message dicts for OpenAI API
        """
        messages = [
            {"role": "system", "content": system_prompt}
        ]

        # Add previous messages (limit to last 20 to avoid context overflow)
        if chat_history:
            recent_history = chat_history[-20:] if len(chat_history) > 20 else chat_history
            for msg in recent_history:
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

    def _convert_tools_to_openai_format(self, tool_definitions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Convert tool definitions from Anthropic format to OpenAI format.

        Args:
            tool_definitions: List of tool definitions in Anthropic format

        Returns:
            List of tool definitions in OpenAI format
        """
        openai_tools = []
        for tool in tool_definitions:
            openai_tools.append({
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["input_schema"]
                }
            })
        return openai_tools

    def _clean_output(self, text: str) -> str:
        """
        Clean output text to remove escaped characters and ensure clean formatting.

        Args:
            text: Raw output text

        Returns:
            Cleaned text with proper formatting
        """
        # The text should already be clean from OpenAI, but just in case
        # we ensure no literal \n or \t appear
        cleaned = text.replace("\\n", "\n").replace("\\t", "    ")

        # Remove excessive blank lines
        lines = cleaned.split("\n")
        result_lines = []
        prev_blank = False

        for line in lines:
            is_blank = line.strip() == ""
            if is_blank and prev_blank:
                continue  # Skip consecutive blank lines
            result_lines.append(line)
            prev_blank = is_blank

        return "\n".join(result_lines).strip()


# Singleton instance
_smart_orchestrator: Optional[SmartOrchestrator] = None


def get_smart_orchestrator() -> SmartOrchestrator:
    """Get the smart orchestrator instance (singleton)."""
    global _smart_orchestrator
    if _smart_orchestrator is None:
        _smart_orchestrator = SmartOrchestrator()
    return _smart_orchestrator
