"""
Pydantic models for request/response validation and database schemas.
"""

from datetime import datetime, date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, EmailStr
from enum import Enum


# ============================================================================
# Enums
# ============================================================================

class ExpenseCategory(str, Enum):
    GROCERIES = "groceries"
    DINING = "dining"
    TRANSPORTATION = "transportation"
    UTILITIES = "utilities"
    ENTERTAINMENT = "entertainment"
    HEALTHCARE = "healthcare"
    SHOPPING = "shopping"
    RENT = "rent"
    OTHER = "other"


class GoalStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


# ============================================================================
# Auth Models
# ============================================================================

class SignUpRequest(BaseModel):
    """Request model for user sign up / registration"""
    phone_number: str = Field(..., min_length=10, max_length=20, description="Phone number with country code")
    full_name: str = Field(..., min_length=1, max_length=200)
    gender: Optional[str] = Field(None, max_length=50)
    date_of_birth: Optional[date] = None
    email: Optional[EmailStr] = None
    image_id: Optional[str] = Field(None, description="Avatar/profile image identifier")


class SignInRequestOTP(BaseModel):
    """Request model for requesting OTP code"""
    phone_number: str = Field(..., min_length=10, max_length=20)


class SignInVerifyOTP(BaseModel):
    """Request model for verifying OTP and getting access token"""
    phone_number: str = Field(..., min_length=10, max_length=20)
    otp: str = Field(..., min_length=4, max_length=6, description="OTP code")


class UpdatePhoneRequestOTP(BaseModel):
    """Request model for updating phone number - step 1: request OTP"""
    new_phone_number: str = Field(..., min_length=10, max_length=20)


class UpdatePhoneVerifyOTP(BaseModel):
    """Request model for updating phone number - step 2: verify OTP"""
    new_phone_number: str = Field(..., min_length=10, max_length=20)
    otp: str = Field(..., min_length=4, max_length=6)


class UpdateProfileRequest(BaseModel):
    """Request model for updating user profile"""
    full_name: Optional[str] = Field(None, min_length=1, max_length=200)
    gender: Optional[str] = Field(None, max_length=50)
    date_of_birth: Optional[date] = None
    email: Optional[EmailStr] = None
    image_id: Optional[str] = None


class UserProfile(BaseModel):
    """User profile response model"""
    id: str
    phone_number: str
    full_name: str
    gender: Optional[str] = None
    date_of_birth: Optional[date] = None
    email: Optional[str] = None
    image_id: Optional[str] = None
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT token response"""
    access_token: str
    token_type: str = "bearer"


class OTPResponse(BaseModel):
    """OTP generation response (dev mode returns OTP, prod just confirms sent)"""
    message: str
    otp_code: Optional[str] = Field(None, description="Only returned in development mode")


# ============================================================================
# Request Models
# ============================================================================

class ChatRequest(BaseModel):
    """Request model for /chat endpoint"""
    thread_id: Optional[str] = Field(None, description="Chat thread ID (creates new if not provided)")
    message: str = Field(..., min_length=1, description="User's message")


class AddExpenseRequest(BaseModel):
    """Request model for adding a new expense"""
    amount: float = Field(..., gt=0, description="Expense amount (must be positive)")
    category: ExpenseCategory
    note: Optional[str] = Field(None, max_length=500)
    timestamp: Optional[datetime] = None


class CreateGoalRequest(BaseModel):
    """Request model for creating a financial goal"""
    name: str = Field(..., min_length=1, max_length=200)
    icon: Optional[str] = Field("🎯", max_length=10)
    description: Optional[str] = Field(None, max_length=1000)
    target_amount: float = Field(..., gt=0, alias="total_contribution")
    current_amount: float = Field(default=0.0, ge=0, alias="current_contribution")
    deadline: Optional[datetime] = None
    color: Optional[str] = Field("#4CAF50", max_length=20)
    monthly_recurring_contribution: Optional[float] = Field(0.0, ge=0)

    class Config:
        populate_by_name = True  # Allow both field names and aliases


class UpdateGoalRequest(BaseModel):
    """Request model for updating a goal"""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    icon: Optional[str] = Field(None, max_length=10)
    description: Optional[str] = Field(None, max_length=1000)
    target_amount: Optional[float] = Field(None, gt=0, alias="total_contribution")
    current_amount: Optional[float] = Field(None, ge=0, alias="current_contribution")
    deadline: Optional[datetime] = None
    color: Optional[str] = Field(None, max_length=20)

    class Config:
        populate_by_name = True


class AddDebtRequest(BaseModel):
    """Request model for adding a debt"""
    creditor: str = Field(..., min_length=1, max_length=200)
    total_amount: float = Field(..., gt=0)
    remaining_amount: float = Field(..., gt=0)
    monthly_payment: float = Field(..., gt=0)
    due_date: int = Field(..., ge=1, le=31, description="Day of month payment is due")


# ============================================================================
# Response Models
# ============================================================================

class ChatResponse(BaseModel):
    """Response model for /chat endpoint"""
    reply: str
    thread_id: str
    tool_calls: Optional[List[str]] = None


class Expense(BaseModel):
    """Expense record"""
    id: str
    user_id: str
    amount: float
    category: str
    note: Optional[str] = None
    timestamp: datetime
    created_at: datetime


class SpendingSummary(BaseModel):
    """Spending summary response"""
    user_id: str
    period: str
    total: float
    by_category: Dict[str, float]
    transaction_count: int


class Goal(BaseModel):
    """Financial goal record"""
    id: str
    user_id: str
    name: str
    icon: Optional[str] = None
    description: Optional[str] = None
    target_amount: float
    current_amount: float
    progress_percentage: float
    status: str
    deadline: Optional[datetime] = None
    color: Optional[str] = None
    monthly_recurring_contribution: Optional[float] = None
    days_left: Optional[int] = None
    created_at: datetime


class ContributionHistory(BaseModel):
    """Contribution history record"""
    amount: float
    date: date
    currency_type: str = "USD"


class GoalDetail(BaseModel):
    """Detailed goal information including contribution history"""
    id: str
    name: str
    icon: Optional[str] = None
    description: Optional[str] = None
    current_contribution: float
    total_contribution: float
    days_left: Optional[int] = None
    monthly_recurring_contribution: float
    color: Optional[str] = None
    contribution_history: List[ContributionHistory] = []


class GoalSummary(BaseModel):
    """Goal summary for list view"""
    id: str
    name: str
    icon: Optional[str] = None
    description: Optional[str] = None
    progress: float  # 0-100 percentage
    current_contribution: float
    total_contribution: float
    days_left: Optional[int] = None
    monthly_recurring_contribution: float
    color: Optional[str] = None


class GoalProgress(BaseModel):
    """Goal progress summary"""
    user_id: str
    goals: List[Goal]
    total_goals: int
    completed_goals: int


class Debt(BaseModel):
    """Debt record"""
    id: str
    user_id: str
    creditor: str
    total_amount: float
    remaining_amount: float
    monthly_payment: float
    due_date: int
    created_at: datetime


class DebtSummary(BaseModel):
    """Debt summary for a specific period"""
    user_id: str
    month: str
    total_debt: float
    monthly_obligations: float
    debts: List[Debt]


class ChatMessage(BaseModel):
    """Chat message record"""
    id: Optional[str] = None
    thread_id: str
    role: str  # 'user' or 'assistant'
    content: str
    timestamp: datetime
    tool_calls: Optional[List[Dict[str, Any]]] = None


# ============================================================================
# Tool Response Models (for AI function calling)
# ============================================================================

class ToolResult(BaseModel):
    """Generic tool execution result"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    """Error response model"""
    error: str
    detail: Optional[str] = None
    status_code: int = 400


# ============================================================================
# Dashboard Models
# ============================================================================

class SectorOverview(BaseModel):
    """Sector breakdown in portfolio"""
    sector: str  # e.g., "cash", "investments", "savings", "debt"
    portion_percent: float  # 0-100


class DashboardResponse(BaseModel):
    """Dashboard summary response"""
    net_worth: float
    not_invested_money: float
    insights: List[str]  # List of insights/recommendations
    overview: List[SectorOverview]  # Portfolio sector breakdown


# ============================================================================
# Speech-to-Text Models
# ============================================================================

class TranscriptResponse(BaseModel):
    """Speech-to-text transcript response"""
    transcript: str


# ============================================================================
# Role Enum
# ============================================================================

class UserRole(str, Enum):
    CUSTOMER = "CUSTOMER"
    CAFE = "CAFE"
    ADMIN = "ADMIN"


class Platform(str, Enum):
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    YOUTUBE = "youtube"


class CampaignStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class SubmissionStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    ELIMINATED = "ELIMINATED"
    PAID = "PAID"


class WithdrawalStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"


class WithdrawalMethod(str, Enum):
    BANK_TRANSFER = "bank_transfer"
    PAYPAL = "paypal"
    MOBILE_MONEY = "mobile_money"
    CRYPTO = "crypto"


# ============================================================================
# Auth Models (Extended for Roles)
# ============================================================================

class RegisterRequest(BaseModel):
    """Request model for user registration with role"""
    phone_number: str = Field(..., min_length=10, max_length=20)
    full_name: str = Field(..., min_length=1, max_length=200)
    role: UserRole = Field(default=UserRole.CUSTOMER)
    email: Optional[EmailStr] = None
    # For CAFE role
    business_name: Optional[str] = Field(None, max_length=200)


class AuthMeResponse(BaseModel):
    """Response for GET /auth/me"""
    id: str
    phone_number: str
    full_name: str
    role: str
    email: Optional[str] = None
    created_at: datetime
    profile: Optional[Dict[str, Any]] = None  # Customer or Cafe profile


# ============================================================================
# Cafe Models
# ============================================================================

class CafeProfileCreate(BaseModel):
    """Request model for creating/updating cafe profile"""
    business_name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    logo_url: Optional[str] = None
    cover_image_url: Optional[str] = None
    website_url: Optional[str] = None
    instagram_handle: Optional[str] = Field(None, max_length=100)
    tiktok_handle: Optional[str] = Field(None, max_length=100)


class CafeProfileUpdate(BaseModel):
    """Request model for updating cafe profile"""
    business_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    logo_url: Optional[str] = None
    cover_image_url: Optional[str] = None
    website_url: Optional[str] = None
    instagram_handle: Optional[str] = Field(None, max_length=100)
    tiktok_handle: Optional[str] = Field(None, max_length=100)


class CafeProfileResponse(BaseModel):
    """Cafe profile response"""
    id: str
    user_id: str
    business_name: str
    description: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    logo_url: Optional[str] = None
    cover_image_url: Optional[str] = None
    website_url: Optional[str] = None
    instagram_handle: Optional[str] = None
    tiktok_handle: Optional[str] = None
    qr_code_id: str
    is_active: bool
    created_at: datetime


class CafePublicInfo(BaseModel):
    """Public cafe info (for QR scan)"""
    id: str
    business_name: str
    description: Optional[str] = None
    logo_url: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    instagram_handle: Optional[str] = None
    tiktok_handle: Optional[str] = None
    active_campaigns_count: int = 0


# ============================================================================
# Campaign Models
# ============================================================================

class CampaignCreate(BaseModel):
    """Request model for creating a campaign"""
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    instructions: Optional[str] = None
    hashtags: Optional[List[str]] = None
    platforms: List[Platform] = [Platform.TIKTOK, Platform.INSTAGRAM]
    views_per_unit: int = Field(default=1000, gt=0)
    pay_per_unit: float = Field(..., gt=0)
    total_budget: float = Field(..., gt=0)
    min_followers: int = Field(default=0, ge=0)
    end_date: Optional[datetime] = None


class CampaignUpdate(BaseModel):
    """Request model for updating a campaign"""
    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    instructions: Optional[str] = None
    hashtags: Optional[List[str]] = None
    platforms: Optional[List[Platform]] = None
    views_per_unit: Optional[int] = Field(None, gt=0)
    pay_per_unit: Optional[float] = Field(None, gt=0)
    total_budget: Optional[float] = Field(None, gt=0)
    min_followers: Optional[int] = Field(None, ge=0)
    status: Optional[CampaignStatus] = None
    end_date: Optional[datetime] = None


class CampaignResponse(BaseModel):
    """Campaign response"""
    id: str
    cafe_id: str
    title: str
    description: Optional[str] = None
    instructions: Optional[str] = None
    hashtags: Optional[List[str]] = None
    platforms: List[str]
    views_per_unit: int
    pay_per_unit: float
    total_budget: float
    remaining_budget: float
    min_followers: int
    status: str
    qr_code_id: str  # Unique QR code for this campaign
    start_date: datetime
    end_date: Optional[datetime] = None
    created_at: datetime
    submissions_count: int = 0
    pending_submissions_count: int = 0


class CampaignPublic(BaseModel):
    """Public campaign info for customers"""
    id: str
    title: str
    description: Optional[str] = None
    instructions: Optional[str] = None
    hashtags: Optional[List[str]] = None
    platforms: List[str]
    views_per_unit: int
    pay_per_unit: float
    min_followers: int
    status: str
    end_date: Optional[datetime] = None


class CampaignQRInfo(BaseModel):
    """Campaign info returned from QR code scan"""
    campaign_id: str
    campaign_title: str
    campaign_description: Optional[str] = None
    campaign_instructions: Optional[str] = None
    hashtags: Optional[List[str]] = None
    platforms: List[str]
    views_per_unit: int
    pay_per_unit: float
    min_followers: int
    qr_code_id: str
    cafe_id: str
    cafe_name: str
    cafe_logo_url: Optional[str] = None
    cafe_city: Optional[str] = None
    cafe_country: Optional[str] = None


# ============================================================================
# Affiliate Link Models
# ============================================================================

class AffiliateLinkCreate(BaseModel):
    """Request to create affiliate link via QR code"""
    qr_code_id: str = Field(..., min_length=1)


class AffiliateLinkResponse(BaseModel):
    """Affiliate link response"""
    id: str
    customer_id: str
    cafe_id: str
    cafe_name: str
    cafe_logo_url: Optional[str] = None
    is_active: bool
    created_at: datetime
    active_campaigns_count: int = 0


# ============================================================================
# Video Submission Models
# ============================================================================

class VideoSubmissionCreate(BaseModel):
    """Request to submit a video"""
    campaign_id: str
    post_url: str = Field(..., min_length=1)
    platform: Platform


class VideoSubmissionResponse(BaseModel):
    """Video submission response"""
    id: str
    customer_id: str
    campaign_id: str
    cafe_id: str
    post_url: str
    platform: str
    views_count: int
    likes_count: int
    comments_count: int
    payout_amount: float
    status: str
    elimination_reason: Optional[str] = None
    submitted_at: datetime
    reviewed_at: Optional[datetime] = None


class VideoModerationApprove(BaseModel):
    """Request to approve a video submission"""
    views_count: int = Field(..., ge=0)


class VideoModerationEliminate(BaseModel):
    """Request to eliminate a video submission"""
    reason: str = Field(..., min_length=1, max_length=500)


# ============================================================================
# Customer Profile Models
# ============================================================================

class CustomerProfileUpdate(BaseModel):
    """Request to update customer profile"""
    bio: Optional[str] = None
    instagram_handle: Optional[str] = Field(None, max_length=100)
    tiktok_handle: Optional[str] = Field(None, max_length=100)


class CustomerProfileResponse(BaseModel):
    """Customer profile response"""
    id: str
    user_id: str
    wallet_balance: float
    total_earned: float
    total_withdrawn: float
    bio: Optional[str] = None
    instagram_handle: Optional[str] = None
    tiktok_handle: Optional[str] = None
    created_at: datetime


class WalletResponse(BaseModel):
    """Wallet balance response"""
    balance: float
    total_earned: float
    total_withdrawn: float
    pending_withdrawals: float = 0.0


class WalletTransaction(BaseModel):
    """Wallet transaction record"""
    id: str
    type: str
    amount: float
    balance_after: float
    description: Optional[str] = None
    created_at: datetime


# ============================================================================
# Withdrawal Models
# ============================================================================

class WithdrawalCreate(BaseModel):
    """Request to create a withdrawal"""
    amount: float = Field(..., gt=0)
    method: WithdrawalMethod
    account_details: Dict[str, Any] = Field(default_factory=dict)


class WithdrawalResponse(BaseModel):
    """Withdrawal response"""
    id: str
    customer_id: str
    amount: float
    method: str
    account_details: Dict[str, Any]
    status: str
    rejection_reason: Optional[str] = None
    processed_at: Optional[datetime] = None
    created_at: datetime


class WithdrawalStatusUpdate(BaseModel):
    """Request to update withdrawal status (admin)"""
    status: WithdrawalStatus
    rejection_reason: Optional[str] = None
