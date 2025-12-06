"""
Authentication utilities for JWT token management and OTP handling.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import secrets
import logging

from app.core.config import settings
from app.core.supabase_client import get_supabase_client

logger = logging.getLogger(__name__)

# HTTP Bearer token scheme for Swagger/OpenAPI
security = HTTPBearer()


# ============================================================================
# JWT Token Functions
# ============================================================================

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.

    Args:
        data: Dictionary of claims to encode in the token
        expires_delta: Optional expiration time delta (default: from settings)

    Returns:
        Encoded JWT token string
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        # Default expiration: 7 days
        expire = datetime.utcnow() + timedelta(days=7)

    to_encode.update({"exp": expire, "iat": datetime.utcnow()})

    encoded_jwt = jwt.encode(
        to_encode,
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm
    )

    return encoded_jwt


def decode_access_token(token: str) -> Dict[str, Any]:
    """
    Decode and verify a JWT access token.

    Args:
        token: JWT token string

    Returns:
        Dictionary of decoded claims

    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm]
        )
        return payload

    except JWTError as e:
        logger.error(f"JWT decode error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ============================================================================
# OTP Functions
# ============================================================================

def generate_otp(length: int = 6) -> str:
    """
    Generate a numeric OTP code.
    
    In development mode: Returns static OTP "111111" for easy testing
    In production mode: Returns random OTP

    Args:
        length: Length of OTP (default: 6)

    Returns:
        OTP code as string
    """
    # Use static OTP in development for easy testing
    if settings.app_env == "development":
        return "111111"  # 6 ones for easy testing
    
    # Generate random OTP in production
    return ''.join([str(secrets.randbelow(10)) for _ in range(length)])


async def create_and_store_otp(phone_number: str, expiry_minutes: int = 5) -> str:
    """
    Generate an OTP and store it in the database.

    Args:
        phone_number: Phone number to associate with OTP
        expiry_minutes: OTP validity period in minutes (default: 5)

    Returns:
        Generated OTP code
    """
    db = get_supabase_client()
    otp_code = generate_otp(6)
    expires_at = datetime.utcnow() + timedelta(minutes=expiry_minutes)

    # Store OTP in database
    otp_data = {
        "phone_number": phone_number,
        "otp_code": otp_code,
        "expires_at": expires_at.isoformat(),
        "used": False
    }

    try:
        db.client.table("phone_otps").insert(otp_data).execute()
        logger.info(f"Created OTP for {phone_number}")

        # In development, log the OTP
        if settings.app_env == "development":
            logger.info(f"[DEV] OTP for {phone_number}: {otp_code}")

        return otp_code

    except Exception as e:
        logger.error(f"Error storing OTP: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate OTP"
        )


async def verify_otp(phone_number: str, otp_code: str) -> bool:
    """
    Verify an OTP code for a phone number.

    Args:
        phone_number: Phone number
        otp_code: OTP code to verify

    Returns:
        True if OTP is valid, False otherwise
    """
    db = get_supabase_client()

    try:
        # Find the most recent unused OTP for this phone number
        response = (
            db.client.table("phone_otps")
            .select("*")
            .eq("phone_number", phone_number)
            .eq("otp_code", otp_code)
            .eq("used", False)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )

        if not response.data:
            logger.warning(f"No matching OTP found for {phone_number}")
            return False

        otp_record = response.data[0]

        # Check if OTP has expired
        expires_at = datetime.fromisoformat(otp_record["expires_at"].replace("Z", "+00:00"))
        if datetime.utcnow() > expires_at.replace(tzinfo=None):
            logger.warning(f"OTP expired for {phone_number}")
            return False

        # Mark OTP as used
        db.client.table("phone_otps").update({"used": True}).eq("id", otp_record["id"]).execute()

        logger.info(f"OTP verified successfully for {phone_number}")
        return True

    except Exception as e:
        logger.error(f"Error verifying OTP: {e}")
        return False


# ============================================================================
# User Authentication Dependency
# ============================================================================

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """
    FastAPI dependency to get the current authenticated user from JWT token.

    This dependency:
    1. Extracts the JWT token from the Authorization header
    2. Decodes and validates the token
    3. Fetches the user from the database
    4. Returns the user object

    Usage in endpoints:
        @router.get("/protected")
        async def protected_route(current_user: dict = Depends(get_current_user)):
            user_id = current_user["id"]
            ...

    Raises:
        HTTPException: If token is invalid or user not found
    """
    token = credentials.credentials

    # Decode token
    payload = decode_access_token(token)

    # Extract user_id from token
    user_id: str = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Fetch user from database
    db = get_supabase_client()
    try:
        response = db.client.table("app_users").select("*").eq("id", user_id).execute()

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

        user = response.data[0]
        logger.debug(f"Authenticated user: {user['id']}")

        return user

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to authenticate user"
        )


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        HTTPBearer(auto_error=False)
    )
) -> Optional[Dict[str, Any]]:
    """
    Optional authentication dependency.

    Returns the current user if authenticated, None otherwise.
    Useful for endpoints that work differently for authenticated vs anonymous users.
    """
    if credentials is None:
        return None

    try:
        return await get_current_user(credentials)
    except HTTPException:
        return None


# ============================================================================
# Role-Based Access Control
# ============================================================================

def require_role(allowed_roles: list):
    """
    Dependency factory for role-based access control.

    Usage:
        @router.get("/cafe-only")
        async def cafe_route(user: dict = Depends(require_role(["CAFE"]))):
            ...
    """
    async def role_checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        user_role = current_user.get("role", "CUSTOMER")
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role: {allowed_roles}"
            )
        return current_user
    return role_checker


async def get_current_customer(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Dependency to get current user and verify they are a CUSTOMER."""
    if current_user.get("role", "CUSTOMER") != "CUSTOMER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is only for customers"
        )
    return current_user


async def get_current_cafe(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Dependency to get current user and verify they are a CAFE."""
    if current_user.get("role") != "CAFE":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is only for cafes"
        )
    return current_user


async def get_current_admin(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Dependency to get current user and verify they are an ADMIN."""
    if current_user.get("role") != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is only for admins"
        )
    return current_user


async def get_customer_profile(current_user: Dict[str, Any] = Depends(get_current_customer)) -> Dict[str, Any]:
    """Get the customer profile for the current user, creating if needed."""
    db = get_supabase_client()

    try:
        # Try to get existing profile
        response = db.client.table("customer_profiles").select("*").eq("user_id", current_user["id"]).execute()

        if response.data:
            return response.data[0]

        # Create new profile if doesn't exist
        new_profile = {
            "user_id": current_user["id"],
            "wallet_balance": 0.0,
            "total_earned": 0.0,
            "total_withdrawn": 0.0
        }
        response = db.client.table("customer_profiles").insert(new_profile).execute()

        if response.data:
            return response.data[0]

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create customer profile"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting customer profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get customer profile"
        )


async def get_cafe_profile(current_user: Dict[str, Any] = Depends(get_current_cafe)) -> Dict[str, Any]:
    """Get the cafe profile for the current user."""
    db = get_supabase_client()

    try:
        response = db.client.table("cafe_profiles").select("*").eq("user_id", current_user["id"]).execute()

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cafe profile not found. Please complete your profile setup."
            )

        return response.data[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting cafe profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get cafe profile"
        )
