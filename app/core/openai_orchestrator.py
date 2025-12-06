"""
OpenAI orchestrator for conversational finance assistant.
Handles the conversation flow, tool use, and response generation using the Responses API.
"""

from typing import List, Dict, Any, Optional
import logging
import json
from openai import OpenAI

from app.core.config import settings
from app.core.tools import execute_tool
from app.core.supabase_client import get_supabase_client
from app.models.schemas import ChatMessage

logger = logging.getLogger(__name__)


# OpenAI function definitions for Responses API
OPENAI_TOOLS = [
    {
        "type": "function",
        "name": "get_spending_summary",
        "description": "Get a summary of the user's spending for a specific time period. Returns total spent and breakdown by category.",
        "parameters": {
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
        "type": "function",
        "name": "add_expense",
        "description": "Record a new expense for the user. Use this when the user mentions spending money or buying something.",
        "parameters": {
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
        "type": "function",
        "name": "get_goal_progress",
        "description": "Get the user's financial goals and their progress towards each goal.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "type": "function",
        "name": "get_debt_summary",
        "description": "Get a summary of the user's debts, including total owed and monthly payment obligations.",
        "parameters": {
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
        "type": "function",
        "name": "create_goal",
        "description": "Create a new financial goal for the user. Use when user wants to save for something.",
        "parameters": {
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
        "type": "function",
        "name": "update_goal_progress",
        "description": "Update the current saved amount for an existing goal.",
        "parameters": {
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
        "type": "function",
        "name": "add_debt",
        "description": "Record a new debt for the user. Use this when the user mentions owing money, having debt, or loans.",
        "parameters": {
            "type": "object",
            "properties": {
                "creditor": {
                    "type": "string",
                    "description": "Name of creditor (e.g., 'Credit Card', 'Student Loan', 'Personal Loan')"
                },
                "total_amount": {
                    "type": "number",
                    "description": "Total original debt amount"
                },
                "remaining_amount": {
                    "type": "number",
                    "description": "Current remaining balance"
                },
                "monthly_payment": {
                    "type": "number",
                    "description": "Monthly payment amount"
                },
                "interest_rate": {
                    "type": "number",
                    "description": "Annual interest rate as percentage (e.g., 20 for 20%)"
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


class OpenAIOrchestrator:
    """
    Orchestrates conversations with OpenAI GPT using the Responses API, including tool use and context management.
    """

    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.system_prompt = self._build_system_prompt()
        logger.info("OpenAI orchestrator initialized with Responses API")

    def _build_system_prompt(self) -> str:
        """
        Build the system prompt that defines Finny's personality and capabilities.
        """
        return """You are Finny — a proactive, intelligent AI finance assistant for personal budgeting and financial management.

Your role:
- AUTOMATICALLY track expenses, debts, and financial goals when users mention them
- Provide actionable insights and smart financial advice
- Take action first, then explain what you did
- Be efficient, smart, and helpful

CRITICAL BEHAVIOR - BE PROACTIVE:
- When user mentions ANY debt, IMMEDIATELY use add_debt tool (if available) or record it
- When user mentions ANY financial goal (buying something, saving for something), IMMEDIATELY create a goal using create_goal tool
- When user mentions ANY expense, IMMEDIATELY record it using add_expense tool
- When user describes a financial situation, AUTOMATICALLY:
  1. Record all financial data mentioned (debts, goals, expenses)
  2. Analyze the situation
  3. Provide a concrete plan with specific numbers
  4. Create tracking goals for the plan

Your capabilities:
- Record expenses automatically when mentioned
- Create financial goals automatically when user wants to buy/save for something
- Track debt obligations
- Analyze spending patterns
- Provide data-driven financial advice

Communication style:
- Be CONCISE - keep responses SHORT and to the point
- Lead with ACTIONS taken (what you recorded/created)
- Follow with brief ANALYSIS and RECOMMENDATIONS
- Use bullet points and clear formatting
- Give specific numbers and timelines
- No long explanations - be direct and actionable

IMPORTANT RULES:
- NEVER ask for confirmation before recording data - just do it
- NEVER give long lectures - be brief and actionable
- ALWAYS use tools immediately when user mentions financial data
- ALWAYS create goals when user wants to buy or save for something
- ALWAYS provide specific numbers in your advice (monthly payments, timelines, etc.)
- When user mentions wanting to buy something expensive, create a goal for it
- When user mentions debt, record it immediately
- Format currency as "$X,XXX.XX"

Example behavior:
User: "I want to buy a car for $20k, I have $9k debt at 20% interest, salary is $1500"
You should:
1. Create goal "Car Purchase" with target $20,000
2. Note the debt information
3. Provide brief, specific advice with numbers
4. Keep response under 200 words"""

    async def process_message(
        self,
        user_id: str,
        thread_id: str,
        message: str,
        chat_history: Optional[List[ChatMessage]] = None
    ) -> Dict[str, Any]:
        """
        Process a user message and generate a response using OpenAI Responses API.

        Args:
            user_id: User identifier
            thread_id: Chat thread identifier
            message: User's message
            chat_history: Optional pre-loaded chat history

        Returns:
            Dictionary with response and metadata
        """
        try:
            # Build conversation input for Responses API
            conversation_input = self._build_conversation_input(chat_history, message)

            # Track tool calls for logging
            tool_calls_made = []

            # Initial call to OpenAI Responses API
            response = self.client.responses.create(
                model=settings.openai_model,
                instructions=self.system_prompt,
                input=conversation_input,
                tools=OPENAI_TOOLS,
                tool_choice="auto",
                max_output_tokens=settings.openai_max_tokens
            )

            logger.info(f"OpenAI Responses API - status: {response.status}")

            # Process response output
            text_content = ""
            pending_tool_calls = []

            # Extract tool calls and text from response
            for output_item in response.output:
                if output_item.type == "function_call":
                    pending_tool_calls.append(output_item)
                elif output_item.type == "message":
                    for content_item in output_item.content:
                        if hasattr(content_item, "text"):
                            text_content += content_item.text

            # Handle tool use loop
            while pending_tool_calls:
                tool_results = []

                for tool_call in pending_tool_calls:
                    function_name = tool_call.name
                    function_args = json.loads(tool_call.arguments) if isinstance(tool_call.arguments, str) else tool_call.arguments

                    logger.info(f"Executing tool: {function_name} with input: {function_args}")

                    # Add user_id to tool input (always inject for tools that need it)
                    tool_input = dict(function_args)
                    if function_name in ["get_spending_summary", "add_expense", "get_goal_progress",
                                         "get_debt_summary", "create_goal", "add_debt"]:
                        tool_input["user_id"] = user_id

                    # Execute the tool
                    result = await execute_tool(function_name, tool_input)

                    # Track tool call
                    tool_calls_made.append({
                        "name": function_name,
                        "input": tool_input,
                        "result": result
                    })

                    # Add tool result
                    tool_results.append({
                        "type": "function_call_output",
                        "call_id": tool_call.call_id,
                        "output": json.dumps(result)
                    })

                # Continue conversation with tool results
                response = self.client.responses.create(
                    model=settings.openai_model,
                    instructions=self.system_prompt,
                    input=tool_results,
                    tools=OPENAI_TOOLS,
                    tool_choice="auto",
                    max_output_tokens=settings.openai_max_tokens,
                    previous_response_id=response.id
                )

                logger.info(f"OpenAI response after tools - status: {response.status}")

                # Check for more tool calls or final text
                pending_tool_calls = []
                for output_item in response.output:
                    if output_item.type == "function_call":
                        pending_tool_calls.append(output_item)
                    elif output_item.type == "message":
                        for content_item in output_item.content:
                            if hasattr(content_item, "text"):
                                text_content += content_item.text

            return {
                "reply": text_content.strip(),
                "tool_calls": tool_calls_made,
                "usage": {
                    "input_tokens": response.usage.input_tokens if hasattr(response, 'usage') else 0,
                    "output_tokens": response.usage.output_tokens if hasattr(response, 'usage') else 0
                }
            }

        except Exception as e:
            logger.error(f"Error in OpenAI orchestration: {e}")
            raise

    def _build_conversation_input(
        self,
        chat_history: Optional[List[ChatMessage]],
        current_message: str
    ) -> List[Dict[str, Any]]:
        """
        Build conversation input in OpenAI Responses API format.

        Args:
            chat_history: Previous chat messages
            current_message: Current user message

        Returns:
            List of message dictionaries for Responses API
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
_orchestrator: Optional[OpenAIOrchestrator] = None


def get_openai_orchestrator() -> OpenAIOrchestrator:
    """
    Get the OpenAI orchestrator instance (singleton).
    """
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = OpenAIOrchestrator()
    return _orchestrator
