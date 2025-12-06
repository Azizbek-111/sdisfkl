"""
Puldon Backend - Main FastAPI application.

This module initializes the FastAPI app, configures middleware,
and registers all API routes.
"""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import logging
import time
import os

from app.core.config import settings
from app.api import auth, chat, expenses, goals, debts, dashboard, monitoring, cafe, customer, affiliates, qr, admin
from app.core.monitoring import log_api_request
from app.core.auth import decode_access_token

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    """
    # Startup
    logger.info("=" * 60)
    logger.info("Puldon Backend Starting Up")
    logger.info(f"Environment: {settings.app_env}")
    logger.info(f"OpenAI Model: {settings.openai_model}")
    logger.info("=" * 60)

    yield

    # Shutdown
    logger.info("Puldon Backend Shutting Down")


# Initialize FastAPI app
app = FastAPI(
    title="Puldon API",
    description="AI-powered personal finance assistant with phone + OTP authentication",
    version="1.0.0",
    lifespan=lifespan
)


# ============================================================================
# Middleware Configuration
# ============================================================================

# CORS middleware (configure based on your frontend needs)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Update this in production with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging and monitoring middleware
@app.middleware("http")
async def log_and_monitor_requests(request: Request, call_next):
    """
    Log all incoming requests, their processing time, and store in database for monitoring.
    """
    start_time = time.time()
    error_message = None
    user_id = None

    # Try to extract user_id from JWT token
    try:
        auth_header = request.headers.get("authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            payload = decode_access_token(token)
            user_id = payload.get("sub")
    except:
        pass  # User not authenticated or invalid token

    # Process request
    try:
        response = await call_next(request)
        status_code = response.status_code
    except Exception as e:
        # Handle exceptions during request processing
        error_message = str(e)
        status_code = 500
        response = JSONResponse(
            status_code=500,
            content={"error": "Internal server error", "detail": error_message}
        )

    # Calculate processing time
    process_time = time.time() - start_time

    # Log to console
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {status_code} - "
        f"Time: {process_time:.3f}s"
    )

    # Add custom header with processing time
    response.headers["X-Process-Time"] = str(process_time)

    # Log to database for monitoring (asynchronously, don't block response)
    # Skip monitoring endpoints to avoid infinite loops
    if not request.url.path.startswith("/monitoring"):
        try:
            await log_api_request(
                request=request,
                status_code=status_code,
                response_time=process_time,
                user_id=user_id,
                error_message=error_message if status_code >= 400 else None
            )
        except Exception as e:
            # Don't let monitoring errors break the application
            logger.error(f"Failed to log request to monitoring: {e}")

    return response


# ============================================================================
# Exception Handlers
# ============================================================================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for uncaught exceptions.
    """
    logger.error(f"Unhandled exception: {exc}", exc_info=True)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.app_env == "development" else "An unexpected error occurred"
        }
    )


# ============================================================================
# Route Registration
# ============================================================================

# Include all API routers
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(chat.router)
app.include_router(expenses.router)
app.include_router(goals.router)
app.include_router(debts.router)
app.include_router(monitoring.router)
# UGC Campaign Platform routes
app.include_router(cafe.router)
app.include_router(customer.router)
app.include_router(affiliates.router)
app.include_router(qr.router)
app.include_router(admin.router)


# ============================================================================
# Health Check and Root Endpoints
# ============================================================================

@app.get("/")
async def root():
    """
    Root endpoint - API information.
    """
    return {
        "name": "Puldon API",
        "version": "1.0.0",
        "description": "AI-powered personal finance assistant",
        "status": "running",
        "environment": settings.app_env,
        "authentication": "JWT with phone + OTP"
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint for monitoring.
    """
    return {
        "status": "healthy",
        "timestamp": time.time()
    }


@app.get("/api/info")
async def api_info():
    """
    Get API capabilities and available endpoints.
    """
    return {
        "endpoints": {
            "auth": {
                "POST /auth/signup": "Register new user with phone number",
                "POST /auth/signin/request-otp": "Request OTP for sign in",
                "POST /auth/signin/verify-otp": "Verify OTP and get JWT token",
                "GET /auth/profile": "Get user profile (requires auth)",
                "PATCH /auth/profile": "Update user profile (requires auth)",
                "POST /auth/profile/phone/request-otp": "Request OTP to update phone",
                "POST /auth/profile/phone/verify-otp": "Verify OTP and update phone"
            },
            "dashboard": {
                "GET /dashboard": "Get financial dashboard overview (requires auth)"
            },
            "chat": {
                "POST /chat": "Main conversational interface with Puldon (requires auth)",
                "GET /chat/history/{thread_id}": "Retrieve chat history (requires auth)",
                "POST /chat/speech-to-text": "Convert speech to text (requires auth)",
                "POST /chat/clear": "Clear chat history (requires auth)"
            },
            "expenses": {
                "POST /expenses": "Add a new expense (requires auth)",
                "GET /expenses": "Get expense records (requires auth)",
                "GET /expenses/summary": "Get spending summary (requires auth)"
            },
            "goals": {
                "GET /goals": "List all goals (requires auth)",
                "GET /goals/{goal_id}": "Get goal details (requires auth)",
                "POST /goals": "Create a new financial goal (requires auth)",
                "PUT /goals/{goal_id}": "Update a goal (requires auth)",
                "DELETE /goals/{goal_id}": "Delete a goal (requires auth)",
                "PATCH /goals/{goal_id}/progress": "Update goal progress (requires auth)"
            },
            "debts": {
                "POST /debts": "Add a new debt (requires auth)",
                "GET /debts/summary": "Get debt summary (requires auth)"
            }
        },
        "features": {
            "authentication": "Phone + OTP authentication with JWT tokens",
            "ai_assistant": "OpenAI GPT-powered conversational finance assistant",
            "tool_use": "Automatic data reading and writing based on conversation",
            "chat_memory": "Persistent conversation history",
            "speech_to_text": "Audio transcription for voice input",
            "spending_tracking": "Track expenses by category",
            "goal_management": "Full CRUD for financial goals with contribution history",
            "debt_tracking": "Monitor debts and payment schedules",
            "dashboard": "Financial overview with insights and sector breakdown"
        }
    }



# ============================================================================
# Static Files and Frontend
# ============================================================================

# Mount static files directory for serving HTML, CSS, JS
static_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_path):
    app.mount("/static", StaticFiles(directory=static_path), name="static")
    logger.info(f"Mounted static files from: {static_path}")

# Serve the frontend
@app.get("/app")
async def serve_frontend():
    """
    Serve the Puldon web app frontend.
    """
    frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "index.html")
    if os.path.exists(frontend_path):
        return FileResponse(frontend_path)
    else:
        return {"error": "Frontend not found. Please ensure frontend/index.html exists."}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.app_port,
        reload=settings.app_env == "development"
    )
