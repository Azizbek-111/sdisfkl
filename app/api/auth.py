"""
Authentication API endpoints for Puldon.
Handles user registration, phone + OTP sign-in, and profile management.
"""

from fastapi import APIRouter, HTTPException, Depends, status
from typing import Dict, Any
import logging

from app.models.schemas import (
    SignUpRequest,
    SignInRequestOTP,
    SignInVerifyOTP,
    UpdatePhoneRequestOTP,
    UpdatePhoneVerifyOTP,
    UpdateProfileRequest,
    UserProfile,
    TokenResponse,
    OTPResponse,
    RegisterRequest,
    AuthMeResponse,
    UserRole,
)
import uuid
from app.core.auth import (
    create_access_token,
    create_and_store_otp,
    verify_otp,
    get_current_user,
)
from app.core.supabase_client import get_supabase_client
from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["authentication"])


# ============================================================================
# Registration with Role Support
# ============================================================================

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(request: RegisterRequest):
    """
    Register a new user with role (CUSTOMER or CAFE).

    For CAFE role, business_name is required and a cafe profile is created.
    For CUSTOMER role, a customer profile is created.

    Note: Role is stored in image_id field as workaround if role column doesn't exist.
    """
    db = get_supabase_client()

    try:
        # Check if phone number already exists
        existing = db.client.table("app_users").select("id").eq("phone_number", request.phone_number).execute()

        if existing.data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Phone number already registered"
            )

        # Validate CAFE role requires business_name
        if request.role == UserRole.CAFE and not request.business_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Business name is required for cafe registration"
            )

        # Create user - try with role column first, fallback to image_id
        user_data = {
            "phone_number": request.phone_number,
            "full_name": request.full_name,
            "email": request.email,
        }

        # Try to include role column
        try:
            user_data["role"] = request.role.value
            user_response = db.client.table("app_users").insert(user_data).execute()
        except Exception:
            # Fallback: store role in image_id field (workaround)
            user_data.pop("role", None)
            user_data["image_id"] = f"role:{request.role.value}"
            user_response = db.client.table("app_users").insert(user_data).execute()

        if not user_response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create user"
            )

        user = user_response.data[0]
        logger.info(f"New user registered: {user['id']} ({request.phone_number}) as {request.role.value}")

        # Create role-specific profile - these tables may not exist yet
        try:
            if request.role == UserRole.CAFE:
                # Generate unique QR code ID
                qr_code_id = f"cafe_{uuid.uuid4().hex[:12]}"

                cafe_profile = {
                    "user_id": user["id"],
                    "business_name": request.business_name,
                    "qr_code_id": qr_code_id,
                    "is_active": True
                }
                db.client.table("cafe_profiles").insert(cafe_profile).execute()
                logger.info(f"Cafe profile created for user {user['id']}")

            elif request.role == UserRole.CUSTOMER:
                customer_profile = {
                    "user_id": user["id"],
                    "wallet_balance": 0.0,
                    "total_earned": 0.0,
                    "total_withdrawn": 0.0
                }
                db.client.table("customer_profiles").insert(customer_profile).execute()
                logger.info(f"Customer profile created for user {user['id']}")
        except Exception as profile_error:
            logger.warning(f"Could not create profile (tables may not exist): {profile_error}")

        return {
            "success": True,
            "message": f"User registered successfully as {request.role.value}. Please sign in to continue.",
            "user_id": user["id"],
            "role": request.role.value
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during registration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register user: {str(e)}"
        )


# ============================================================================
# Get Current User with Profile (GET /auth/me)
# ============================================================================

@router.get("/me", response_model=AuthMeResponse)
async def get_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Get the current authenticated user with their role-specific profile.
    """
    db = get_supabase_client()

    try:
        # Get role - check role column first, then image_id workaround
        role = current_user.get("role")
        if not role:
            # Check image_id for role workaround
            image_id = current_user.get("image_id", "")
            if image_id and image_id.startswith("role:"):
                role = image_id.replace("role:", "")
            else:
                role = "CUSTOMER"

        profile = None

        try:
            if role == "CAFE":
                profile_response = db.client.table("cafe_profiles").select("*").eq("user_id", current_user["id"]).execute()
                if profile_response.data:
                    profile = profile_response.data[0]
            elif role == "CUSTOMER":
                profile_response = db.client.table("customer_profiles").select("*").eq("user_id", current_user["id"]).execute()
                if profile_response.data:
                    profile = profile_response.data[0]
        except Exception as profile_error:
            logger.warning(f"Could not fetch profile (tables may not exist): {profile_error}")

        return AuthMeResponse(
            id=current_user["id"],
            phone_number=current_user["phone_number"],
            full_name=current_user["full_name"],
            role=role,
            email=current_user.get("email"),
            created_at=current_user["created_at"],
            profile=profile
        )

    except Exception as e:
        logger.error(f"Error fetching user info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch user information"
        )


# ============================================================================
# Sign Up (Legacy - for backward compatibility)
# ============================================================================

@router.post("/signup", status_code=status.HTTP_200_OK)
async def sign_up(request: SignUpRequest):
    """
    Register a new user with phone number and profile information.

    This endpoint:
    1. Validates the phone number is not already registered
    2. Creates a new user record in users table
    3. Returns success message

    The user will still need to sign in with OTP after registration.
    """
    db = get_supabase_client()

    try:
        # Check if phone number already exists
        existing = db.client.table("app_users").select("id").eq("phone_number", request.phone_number).execute()

        if existing.data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Phone number already registered"
            )

        # Create new user
        user_data = {
            "phone_number": request.phone_number,
            "full_name": request.full_name,
            "gender": request.gender,
            "date_of_birth": request.date_of_birth.isoformat() if request.date_of_birth else None,
            "email": request.email,
            "image_id": request.image_id,
        }

        response = db.client.table("app_users").insert(user_data).execute()

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create user"
            )

        user = response.data[0]
        logger.info(f"New user registered: {user['id']} ({request.phone_number})")

        return {
            "success": True,
            "message": "User registered successfully. Please sign in to continue.",
            "user_id": user["id"]
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during sign up: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register user: {str(e)}"
        )


# ============================================================================
# Sign In - Step 1: Request OTP
# ============================================================================

@router.post("/signin/request-otp", response_model=OTPResponse)
async def request_signin_otp(request: SignInRequestOTP):
    """
    Request an OTP code for sign in.

    This endpoint:
    1. Validates the phone number is registered
    2. Generates a 6-digit OTP code
    3. Stores the OTP in the database with 5-minute expiry
    4. In development mode, returns the OTP in the response
    5. In production, would send OTP via SMS (not implemented here)
    """
    db = get_supabase_client()

    try:
        # Check if user exists
        response = db.client.table("app_users").select("id").eq("phone_number", request.phone_number).execute()

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Phone number not registered. Please sign up first."
            )

        # Generate and store OTP
        otp_code = await create_and_store_otp(request.phone_number, expiry_minutes=5)

        # In development, return the OTP in the response
        if settings.app_env == "development":
            return OTPResponse(
                message=f"OTP sent to {request.phone_number}",
                otp_code=otp_code
            )
        else:
            # In production, just confirm OTP was sent (actual SMS sending would go here)
            return OTPResponse(
                message=f"OTP sent to {request.phone_number}"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error requesting OTP: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send OTP"
        )


# ============================================================================
# Sign In - Step 2: Verify OTP and Get Token
# ============================================================================

@router.post("/signin/verify-otp", response_model=TokenResponse)
async def verify_signin_otp(request: SignInVerifyOTP):
    """
    Verify OTP code and issue JWT access token.

    This endpoint:
    1. Verifies the OTP code
    2. Marks the OTP as used
    3. Creates a JWT access token
    4. Returns the token

    The client should store this token and include it in the
    Authorization header for all subsequent requests:
    Authorization: Bearer <token>
    """
    db = get_supabase_client()

    try:
        # Verify OTP
        is_valid = await verify_otp(request.phone_number, request.otp)

        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired OTP code"
            )

        # Get user
        response = db.client.table("app_users").select("*").eq("phone_number", request.phone_number).execute()

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        user = response.data[0]

        # Create access token
        access_token = create_access_token(
            data={"sub": user["id"], "phone": user["phone_number"]}
        )

        logger.info(f"User signed in: {user['id']}")

        return TokenResponse(
            access_token=access_token,
            token_type="bearer"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error verifying OTP: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to sign in"
        )


# ============================================================================
# Profile - Get
# ============================================================================

@router.get("/profile", response_model=UserProfile)
async def get_profile(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Get the current user's profile information.

    Requires authentication via JWT token in Authorization header.
    """
    try:
        return UserProfile(
            id=current_user["id"],
            phone_number=current_user["phone_number"],
            full_name=current_user["full_name"],
            gender=current_user.get("gender"),
            date_of_birth=current_user.get("date_of_birth"),
            email=current_user.get("email"),
            image_id=current_user.get("image_id"),
            created_at=current_user["created_at"]
        )

    except Exception as e:
        logger.error(f"Error fetching profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch profile"
        )


# ============================================================================
# Profile - Update
# ============================================================================

@router.patch("/profile", status_code=status.HTTP_200_OK)
async def update_profile(
    request: UpdateProfileRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Update the current user's profile information.

    Only provided fields will be updated. Null/missing fields are ignored.
    """
    db = get_supabase_client()

    try:
        # Build update data (only include non-None fields)
        update_data = {}

        if request.full_name is not None:
            update_data["full_name"] = request.full_name
        if request.gender is not None:
            update_data["gender"] = request.gender
        if request.date_of_birth is not None:
            update_data["date_of_birth"] = request.date_of_birth.isoformat()
        if request.email is not None:
            update_data["email"] = request.email
        if request.image_id is not None:
            update_data["image_id"] = request.image_id

        if not update_data:
            return {
                "success": True,
                "message": "No changes to update"
            }

        update_data["updated_at"] = "now()"

        # Update user
        response = (
            db.client.table("app_users")
            .update(update_data)
            .eq("id", current_user["id"])
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update profile"
            )

        logger.info(f"Profile updated for user {current_user['id']}")

        return {
            "success": True,
            "message": "Profile updated successfully",
            "user": response.data[0]
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update profile: {str(e)}"
        )


# ============================================================================
# Update Phone Number - Step 1: Request OTP
# ============================================================================

@router.post("/profile/phone/request-otp", response_model=OTPResponse)
async def request_phone_update_otp(
    request: UpdatePhoneRequestOTP,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Request OTP to update phone number.

    This endpoint:
    1. Validates the new phone number is not already in use
    2. Generates and sends OTP to the new phone number
    """
    db = get_supabase_client()

    try:
        # Check if new phone number is already in use
        existing = (
            db.client.table("app_users")
            .select("id")
            .eq("phone_number", request.new_phone_number)
            .execute()
        )

        if existing.data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Phone number already in use"
            )

        # Generate and store OTP for new phone number
        otp_code = await create_and_store_otp(request.new_phone_number, expiry_minutes=5)

        logger.info(f"OTP requested for phone update: {current_user['id']}")

        # In development, return the OTP
        if settings.app_env == "development":
            return OTPResponse(
                message=f"OTP sent to {request.new_phone_number}",
                otp_code=otp_code
            )
        else:
            return OTPResponse(
                message=f"OTP sent to {request.new_phone_number}"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error requesting phone update OTP: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send OTP"
        )


# ============================================================================
# Update Phone Number - Step 2: Verify OTP and Update
# ============================================================================

@router.post("/profile/phone/verify-otp", status_code=status.HTTP_200_OK)
async def verify_phone_update_otp(
    request: UpdatePhoneVerifyOTP,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Verify OTP and update phone number.

    This endpoint:
    1. Verifies the OTP for the new phone number
    2. Updates the user's phone number
    3. Returns success confirmation
    """
    db = get_supabase_client()

    try:
        # Verify OTP
        is_valid = await verify_otp(request.new_phone_number, request.otp)

        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired OTP code"
            )

        # Update phone number
        response = (
            db.client.table("app_users")
            .update({
                "phone_number": request.new_phone_number,
                "updated_at": "now()"
            })
            .eq("id", current_user["id"])
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update phone number"
            )

        logger.info(f"Phone number updated for user {current_user['id']}")

        return {
            "success": True,
            "message": "Phone number updated successfully",
            "new_phone_number": request.new_phone_number
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating phone number: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update phone number"
        )
