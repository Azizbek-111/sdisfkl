"""
API Monitoring and Logging Module.
Tracks all API requests, response times, and provides metrics.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from fastapi import Request
import logging
import json
import time

from app.core.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)


class APIMonitor:
    """
    API monitoring class to track requests and provide metrics.
    """
    
    def __init__(self):
        self.db = get_supabase_client()
    
    async def log_request(
        self,
        method: str,
        path: str,
        status_code: int,
        response_time: float,
        user_id: Optional[str] = None,
        error_message: Optional[str] = None,
        request_body_size: int = 0,
        response_body_size: int = 0,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """
        Log API request to database.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            path: Request path
            status_code: HTTP status code
            response_time: Response time in seconds
            user_id: Authenticated user ID (if any)
            error_message: Error message (if any)
            request_body_size: Size of request body in bytes
            response_body_size: Size of response body in bytes
            ip_address: Client IP address
            user_agent: Client user agent
        """
        try:
            log_data = {
                "method": method,
                "path": path,
                "status_code": status_code,
                "response_time_ms": round(response_time * 1000, 2),  # Convert to milliseconds
                "user_id": user_id,
                "error_message": error_message,
                "request_body_size": request_body_size,
                "response_body_size": response_body_size,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Insert into api_logs table
            self.db.client.table("api_logs").insert(log_data).execute()
            
        except Exception as e:
            # Don't let logging errors break the application
            logger.error(f"Failed to log API request: {e}")
    
    async def get_metrics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        path_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get API metrics for dashboard.
        
        Args:
            start_date: Start date for metrics (default: last 24 hours)
            end_date: End date for metrics (default: now)
            path_filter: Filter by specific path pattern
        
        Returns:
            Dictionary containing various metrics
        """
        if end_date is None:
            end_date = datetime.utcnow()
        if start_date is None:
            start_date = end_date - timedelta(hours=24)
        
        try:
            # Build query
            query = (
                self.db.client.table("api_logs")
                .select("*")
                .gte("timestamp", start_date.isoformat())
                .lte("timestamp", end_date.isoformat())
            )
            
            if path_filter:
                query = query.ilike("path", f"%{path_filter}%")
            
            response = query.execute()
            logs = response.data
            
            # Calculate metrics
            total_requests = len(logs)
            
            if total_requests == 0:
                return {
                    "total_requests": 0,
                    "avg_response_time_ms": 0,
                    "error_rate": 0,
                    "requests_by_method": {},
                    "requests_by_endpoint": {},
                    "requests_by_status": {},
                    "slowest_endpoints": [],
                    "recent_errors": [],
                    "requests_per_hour": [],
                    "unique_users": 0
                }
            
            # Calculate average response time
            avg_response_time = sum(log.get("response_time_ms", 0) for log in logs) / total_requests
            
            # Calculate error rate
            error_count = sum(1 for log in logs if log.get("status_code", 200) >= 400)
            error_rate = (error_count / total_requests) * 100
            
            # Requests by method
            requests_by_method = {}
            for log in logs:
                method = log.get("method", "UNKNOWN")
                requests_by_method[method] = requests_by_method.get(method, 0) + 1
            
            # Requests by endpoint
            requests_by_endpoint = {}
            for log in logs:
                path = log.get("path", "unknown")
                requests_by_endpoint[path] = requests_by_endpoint.get(path, 0) + 1
            
            # Sort by count and take top 10
            top_endpoints = sorted(
                requests_by_endpoint.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10]
            requests_by_endpoint = dict(top_endpoints)
            
            # Requests by status code
            requests_by_status = {}
            for log in logs:
                status = str(log.get("status_code", 0))
                requests_by_status[status] = requests_by_status.get(status, 0) + 1
            
            # Slowest endpoints (avg response time by endpoint)
            endpoint_times = {}
            endpoint_counts = {}
            for log in logs:
                path = log.get("path", "unknown")
                response_time = log.get("response_time_ms", 0)
                endpoint_times[path] = endpoint_times.get(path, 0) + response_time
                endpoint_counts[path] = endpoint_counts.get(path, 0) + 1
            
            slowest_endpoints = []
            for path, total_time in endpoint_times.items():
                avg_time = total_time / endpoint_counts[path]
                slowest_endpoints.append({
                    "path": path,
                    "avg_response_time_ms": round(avg_time, 2),
                    "request_count": endpoint_counts[path]
                })
            
            slowest_endpoints = sorted(
                slowest_endpoints,
                key=lambda x: x["avg_response_time_ms"],
                reverse=True
            )[:10]
            
            # Recent errors
            recent_errors = [
                {
                    "timestamp": log.get("timestamp"),
                    "method": log.get("method"),
                    "path": log.get("path"),
                    "status_code": log.get("status_code"),
                    "error_message": log.get("error_message"),
                    "user_id": log.get("user_id")
                }
                for log in logs
                if log.get("status_code", 200) >= 400
            ]
            recent_errors = sorted(
                recent_errors,
                key=lambda x: x["timestamp"],
                reverse=True
            )[:20]
            
            # Requests per hour
            hourly_requests = {}
            for log in logs:
                timestamp = datetime.fromisoformat(log.get("timestamp").replace("Z", "+00:00"))
                hour_key = timestamp.strftime("%Y-%m-%d %H:00")
                hourly_requests[hour_key] = hourly_requests.get(hour_key, 0) + 1
            
            requests_per_hour = [
                {"hour": hour, "count": count}
                for hour, count in sorted(hourly_requests.items())
            ]
            
            # Unique users
            unique_users = len(set(log.get("user_id") for log in logs if log.get("user_id")))
            
            return {
                "period": {
                    "start": start_date.isoformat(),
                    "end": end_date.isoformat()
                },
                "total_requests": total_requests,
                "avg_response_time_ms": round(avg_response_time, 2),
                "error_rate": round(error_rate, 2),
                "error_count": error_count,
                "requests_by_method": requests_by_method,
                "requests_by_endpoint": requests_by_endpoint,
                "requests_by_status": requests_by_status,
                "slowest_endpoints": slowest_endpoints,
                "recent_errors": recent_errors,
                "requests_per_hour": requests_per_hour,
                "unique_users": unique_users
            }
            
        except Exception as e:
            logger.error(f"Error getting metrics: {e}")
            raise
    
    async def get_recent_logs(
        self,
        limit: int = 100,
        path_filter: Optional[str] = None,
        status_filter: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get recent API logs.
        
        Args:
            limit: Maximum number of logs to return
            path_filter: Filter by path pattern
            status_filter: Filter by status code
        
        Returns:
            List of recent log entries
        """
        try:
            query = (
                self.db.client.table("api_logs")
                .select("*")
                .order("timestamp", desc=True)
                .limit(limit)
            )
            
            if path_filter:
                query = query.ilike("path", f"%{path_filter}%")
            
            if status_filter:
                query = query.eq("status_code", status_filter)
            
            response = query.execute()
            return response.data
            
        except Exception as e:
            logger.error(f"Error getting recent logs: {e}")
            raise


# Global monitor instance
_monitor: Optional[APIMonitor] = None


def get_api_monitor() -> APIMonitor:
    """Get or create the global API monitor instance."""
    global _monitor
    if _monitor is None:
        _monitor = APIMonitor()
    return _monitor


async def log_api_request(
    request: Request,
    status_code: int,
    response_time: float,
    user_id: Optional[str] = None,
    error_message: Optional[str] = None,
    response_body_size: int = 0
):
    """
    Convenience function to log an API request.
    
    Args:
        request: FastAPI Request object
        status_code: HTTP status code
        response_time: Response time in seconds
        user_id: Authenticated user ID (if any)
        error_message: Error message (if any)
        response_body_size: Size of response body in bytes
    """
    monitor = get_api_monitor()
    
    # Extract request info
    method = request.method
    path = request.url.path
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    
    # Estimate request body size
    request_body_size = 0
    if "content-length" in request.headers:
        try:
            request_body_size = int(request.headers["content-length"])
        except ValueError:
            pass
    
    await monitor.log_request(
        method=method,
        path=path,
        status_code=status_code,
        response_time=response_time,
        user_id=user_id,
        error_message=error_message,
        request_body_size=request_body_size,
        response_body_size=response_body_size,
        ip_address=ip_address,
        user_agent=user_agent
    )

