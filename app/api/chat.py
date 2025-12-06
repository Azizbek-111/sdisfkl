"""
Chat API endpoints for conversational interface with Puldon.
"""

from fastapi import APIRouter, HTTPException, status, Depends, UploadFile, File
from typing import Dict, Any
import logging

from app.models.schemas import ChatRequest, ChatResponse, TranscriptResponse
from app.core.smart_orchestrator import get_smart_orchestrator
from app.core.supabase_client import get_supabase_client
from app.models.utils import generate_thread_id
from app.core.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Main conversational endpoint for Puldon - Smart Financial Coach.

    This endpoint implements the complete 11-step pipeline:
    1. Resolve thread (create if needed)
    2. Save user message
    3. Build active memory context (thread summary, recent messages, financial snapshot)
    4. Retrieve passive memories (vector search for relevant long-term facts)
    5. Build enriched LLM prompt with full context
    6. LLM selects and executes tools
    7. LLM generates final concise reply
    8. Save assistant reply
    9. Update thread summary
    10. Extract and save new memories
    11. Return sharp, clean response

    Requires authentication via JWT token.

    Args:
        request: ChatRequest with optional thread_id and message
        current_user: Authenticated user from JWT

    Returns:
        ChatResponse with reply, thread_id, and optional tool_calls
    """
    try:
        db = get_supabase_client()
        orchestrator = get_smart_orchestrator()
        user_id = current_user["id"]

        # Step 1: Resolve thread (create or use existing)
        thread_id = request.thread_id
        if not thread_id:
            thread_id = await db.create_chat_thread(user_id)
            logger.info(f"Step 1: Created new thread: {thread_id}")
        else:
            logger.info(f"Step 1: Using existing thread: {thread_id}")

        # Load chat history for context
        chat_history = await db.get_chat_history(thread_id, limit=20)
        logger.info(f"Loaded {len(chat_history)} messages from history")

        # Step 2: Save user message to database
        logger.info("Step 2: Saving user message")
        await db.add_chat_message(
            thread_id=thread_id,
            role="user",
            content=request.message
        )

        # Steps 3-11: Process through smart orchestrator
        # (Steps 3-10 handled inside orchestrator)
        result = await orchestrator.process_message(
            user_id=user_id,
            thread_id=thread_id,
            message=request.message,
            chat_history=chat_history
        )

        # Step 8: Save assistant's reply to database
        logger.info("Step 8: Saving assistant reply")
        tool_calls = result.get("tool_calls", [])
        await db.add_chat_message(
            thread_id=thread_id,
            role="assistant",
            content=result["reply"],
            tool_calls=tool_calls if tool_calls else None
        )

        # Extract tool names for response
        tool_names = [tc["name"] for tc in tool_calls] if tool_calls else None

        logger.info(f"Step 11: Chat completed - Tools used: {tool_names}")

        return ChatResponse(
            reply=result["reply"],
            thread_id=thread_id,
            tool_calls=tool_names
        )

    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process chat message: {str(e)}"
        )


@router.get("/history/{thread_id}")
async def get_chat_history(
    thread_id: str,
    limit: int = 20,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Retrieve chat history for a specific thread.

    Requires authentication via JWT token.

    Args:
        thread_id: Thread identifier
        limit: Maximum number of messages to retrieve (default: 20)
        current_user: Authenticated user from JWT

    Returns:
        List of chat messages
    """
    try:
        db = get_supabase_client()
        messages = await db.get_chat_history(thread_id, limit)

        return {
            "thread_id": thread_id,
            "message_count": len(messages),
            "messages": [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat()
                }
                for msg in messages
            ]
        }

    except Exception as e:
        logger.error(f"Error fetching chat history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch chat history: {str(e)}"
        )


@router.post("/speech-to-text", response_model=TranscriptResponse)
async def speech_to_text(
    file: UploadFile = File(..., description="Audio file (mp3, wav, m4a, etc.)"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Convert speech audio to text transcript.

    This endpoint accepts an audio file and returns the transcribed text.
    Currently returns a placeholder response. You can integrate with:
    - OpenAI Whisper API
    - Google Speech-to-Text
    - AWS Transcribe
    - Or any other STT service

    Requires authentication via JWT token.

    Args:
        file: Audio file upload
        current_user: Authenticated user from JWT

    Returns:
        TranscriptResponse with transcript text
    """
    try:
        # Validate file type
        allowed_types = ["audio/mpeg", "audio/wav", "audio/mp4", "audio/m4a", "audio/webm"]
        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported audio format: {file.content_type}"
            )

        # Read file content
        content = await file.read()
        logger.info(f"Received audio file: {file.filename} ({len(content)} bytes)")

        # TODO: Implement actual STT service integration
        # For now, return a placeholder
        # Example with OpenAI Whisper:
        # from openai import OpenAI
        # client = OpenAI()
        # transcript = client.audio.transcriptions.create(
        #     model="whisper-1",
        #     file=content
        # )
        # return TranscriptResponse(transcript=transcript.text)

        # Placeholder response
        transcript = "[Placeholder] This is where the audio transcript would appear after STT processing."

        logger.info(f"STT processing complete for user {current_user['id']}")

        return TranscriptResponse(transcript=transcript)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in speech-to-text: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process audio: {str(e)}"
        )


@router.post("/clear", status_code=status.HTTP_200_OK)
async def clear_chat(
    thread_id: str = None,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Clear chat history for the current user.

    If thread_id is provided, clears that specific thread.
    If thread_id is not provided, clears all chat threads for the user.

    Requires authentication via JWT token.

    Args:
        thread_id: Optional thread ID to clear (if None, clears all user threads)
        current_user: Authenticated user from JWT

    Returns:
        Success confirmation
    """
    try:
        db = get_supabase_client()
        user_id = current_user["id"]

        if thread_id:
            # Clear specific thread
            # First verify the thread belongs to this user
            thread_check = (
                db.client.table("chat_threads")
                .select("user_id")
                .eq("id", thread_id)
                .execute()
            )

            if not thread_check.data or thread_check.data[0]["user_id"] != user_id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Thread not found or access denied"
                )

            # Delete messages for this thread
            db.client.table("chat_messages").delete().eq("thread_id", thread_id).execute()

            # Delete the thread itself
            db.client.table("chat_threads").delete().eq("id", thread_id).execute()

            logger.info(f"Cleared chat thread {thread_id} for user {user_id}")

            return {
                "success": True,
                "message": f"Chat thread {thread_id} cleared successfully"
            }

        else:
            # Clear all threads for this user
            # Get all thread IDs for this user
            threads = (
                db.client.table("chat_threads")
                .select("id")
                .eq("user_id", user_id)
                .execute()
            )

            thread_ids = [t["id"] for t in threads.data]

            if thread_ids:
                # Delete all messages for these threads
                for tid in thread_ids:
                    db.client.table("chat_messages").delete().eq("thread_id", tid).execute()

                # Delete all threads
                db.client.table("chat_threads").delete().eq("user_id", user_id).execute()

            logger.info(f"Cleared all chat threads for user {user_id} ({len(thread_ids)} threads)")

            return {
                "success": True,
                "message": f"All chat history cleared ({len(thread_ids)} threads)",
                "cleared_threads": len(thread_ids)
            }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error clearing chat: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear chat: {str(e)}"
        )
