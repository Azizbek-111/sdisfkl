"""
API Monitoring endpoints for dashboard and metrics.
"""

from fastapi import APIRouter, HTTPException, Query, Depends, status
from fastapi.responses import HTMLResponse, FileResponse
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import logging
import os

from app.core.monitoring import get_api_monitor
from app.core.auth import get_current_user_optional

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/dashboard", response_class=HTMLResponse)
async def monitoring_dashboard():
    """
    Serve the monitoring dashboard HTML page.
    
    This endpoint returns a beautiful web interface for monitoring API calls,
    viewing metrics, and analyzing performance.
    
    Authentication: Not required (can be secured in production)
    """
    dashboard_path = os.path.join(os.path.dirname(__file__), "..", "..", "static", "monitoring_dashboard.html")
    
    # Check if file exists
    if os.path.exists(dashboard_path):
        with open(dashboard_path, "r") as f:
            html_content = f.read()
        return HTMLResponse(content=html_content)
    else:
        # Return inline HTML if file doesn't exist yet
        return HTMLResponse(content="""
        <!DOCTYPE html>
        <html>
        <head>
            <title>API Monitor Dashboard</title>
        </head>
        <body>
            <h1>Monitoring Dashboard</h1>
            <p>Dashboard is being set up...</p>
        </body>
        </html>
        """)


@router.get("/metrics")
async def get_metrics(
    hours: int = Query(24, ge=1, le=168, description="Number of hours to look back (1-168)"),
    path_filter: Optional[str] = Query(None, description="Filter by path pattern"),
    current_user: Optional[Dict[str, Any]] = Depends(get_current_user_optional)
):
    """
    Get API metrics and statistics.
    
    Returns comprehensive metrics including:
    - Total request count
    - Average response time
    - Error rate
    - Requests by method, endpoint, and status code
    - Slowest endpoints
    - Recent errors
    - Requests per hour timeline
    - Unique user count
    
    Query Parameters:
    - hours: Number of hours to look back (default: 24, max: 168/7 days)
    - path_filter: Optional filter by path pattern
    
    Authentication: Optional (shows more data if authenticated as admin)
    """
    try:
        monitor = get_api_monitor()
        
        # Calculate time range
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(hours=hours)
        
        # Get metrics
        metrics = await monitor.get_metrics(
            start_date=start_date,
            end_date=end_date,
            path_filter=path_filter
        )
        
        return metrics
        
    except Exception as e:
        logger.error(f"Error fetching metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch metrics: {str(e)}"
        )


@router.get("/logs")
async def get_logs(
    limit: int = Query(100, ge=1, le=1000, description="Number of logs to return"),
    path_filter: Optional[str] = Query(None, description="Filter by path pattern"),
    status_filter: Optional[int] = Query(None, description="Filter by status code"),
    current_user: Optional[Dict[str, Any]] = Depends(get_current_user_optional)
):
    """
    Get recent API logs.
    
    Returns a list of recent API call logs with details like:
    - Timestamp
    - Method and path
    - Status code
    - Response time
    - User ID (if authenticated)
    - Error message (if any)
    
    Query Parameters:
    - limit: Number of logs to return (default: 100, max: 1000)
    - path_filter: Optional filter by path pattern
    - status_filter: Optional filter by status code (e.g., 200, 404, 500)
    
    Authentication: Optional
    """
    try:
        monitor = get_api_monitor()
        
        logs = await monitor.get_recent_logs(
            limit=limit,
            path_filter=path_filter,
            status_filter=status_filter
        )
        
        return {
            "logs": logs,
            "count": len(logs),
            "filters": {
                "limit": limit,
                "path_filter": path_filter,
                "status_filter": status_filter
            }
        }
        
    except Exception as e:
        logger.error(f"Error fetching logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch logs: {str(e)}"
        )


@router.get("/stats/realtime")
async def realtime_stats(
    minutes: int = Query(5, ge=1, le=60, description="Number of minutes for real-time stats"),
    current_user: Optional[Dict[str, Any]] = Depends(get_current_user_optional)
):
    """
    Get real-time statistics for the last N minutes.
    
    Useful for live monitoring and dashboards.
    
    Query Parameters:
    - minutes: Number of minutes to look back (default: 5, max: 60)
    
    Authentication: Optional
    """
    try:
        monitor = get_api_monitor()
        
        # Calculate time range
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(minutes=minutes)
        
        # Get metrics
        metrics = await monitor.get_metrics(
            start_date=start_date,
            end_date=end_date
        )
        
        # Simplified real-time view
        realtime_data = {
            "period_minutes": minutes,
            "total_requests": metrics["total_requests"],
            "requests_per_minute": round(metrics["total_requests"] / minutes, 2),
            "avg_response_time_ms": metrics["avg_response_time_ms"],
            "error_rate": metrics["error_rate"],
            "error_count": metrics["error_count"],
            "active_users": metrics["unique_users"],
            "top_endpoints": dict(list(metrics["requests_by_endpoint"].items())[:5]),
            "recent_errors": metrics["recent_errors"][:5]
        }
        
        return realtime_data
        
    except Exception as e:
        logger.error(f"Error fetching real-time stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch real-time stats: {str(e)}"
        )


@router.get("/health")
async def monitoring_health():
    """
    Health check for monitoring system.
    
    Returns the status of the monitoring system.
    """
    try:
        monitor = get_api_monitor()
        
        # Test database connection by getting a simple metric
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(minutes=1)
        
        metrics = await monitor.get_metrics(start_date=start_date, end_date=end_date)
        
        return {
            "status": "healthy",
            "monitoring_active": True,
            "database_connected": True,
            "last_check": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Monitoring health check failed: {e}")
        return {
            "status": "unhealthy",
            "monitoring_active": False,
            "database_connected": False,
            "error": str(e),
            "last_check": datetime.utcnow().isoformat()
        }

