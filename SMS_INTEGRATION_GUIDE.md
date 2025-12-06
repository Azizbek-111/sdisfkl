# 📱 SMS OTP Integration Guide

## Current Status

**Currently:** OTP codes are **generated and returned in the API response** for testing.  
**Not Implemented:** Actual SMS sending to phone numbers.

## Why SMS Isn't Sent Yet

1. **Requires SMS Provider:** Need account with Twilio, AWS SNS, or similar
2. **Costs Money:** ~$0.01-0.05 per SMS message
3. **Setup Required:** API keys, phone number verification, etc.
4. **Not Needed for Testing:** The current approach works fine for development

## Current Flow (Development)

```json
POST /auth/signin/request-otp
{
  "phone_number": "+1234567890"
}

Response:
{
  "message": "OTP sent to +1234567890",
  "otp_code": "123456"  // ← OTP returned in response for testing
}
```

Your frontend can:
- Display the OTP on screen during development
- Auto-fill it in the verification form
- Log it to console

## How to Add Real SMS (Production)

### Option 1: Twilio (Recommended - Most Popular)

**Pricing:** $0.0075 per SMS (very cheap)  
**Free Trial:** $15 credit to start

#### Step 1: Sign Up

1. Go to https://www.twilio.com/try-twilio
2. Sign up for free account
3. Get $15 free credit
4. Verify your phone number

#### Step 2: Get Credentials

From Twilio Console:
- **Account SID:** Your account identifier
- **Auth Token:** Your API key
- **Phone Number:** Get a Twilio phone number ($1/month)

#### Step 3: Install Twilio SDK

```bash
pip install twilio
```

Add to `requirements.txt`:
```
twilio>=8.0.0
```

#### Step 4: Update Environment Variables

Add to `.env`:
```bash
# SMS Configuration
SMS_PROVIDER=twilio
TWILIO_ACCOUNT_SID=your_account_sid_here
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_PHONE_NUMBER=+1234567890
```

#### Step 5: Update Config

Add to `app/core/config.py`:

```python
class Settings(BaseSettings):
    # ... existing settings ...
    
    # SMS Configuration
    sms_provider: str = "twilio"
    twilio_account_sid: Optional[str] = None
    twilio_auth_token: Optional[str] = None
    twilio_phone_number: Optional[str] = None
```

#### Step 6: Create SMS Service

Create `app/core/sms.py`:

```python
"""
SMS sending service for OTP codes.
"""

import logging
from typing import Optional
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException

from app.core.config import settings

logger = logging.getLogger(__name__)


class SMSService:
    """Service for sending SMS messages."""
    
    def __init__(self):
        if settings.sms_provider == "twilio":
            if not settings.twilio_account_sid or not settings.twilio_auth_token:
                logger.warning("Twilio credentials not configured")
                self.client = None
            else:
                self.client = Client(
                    settings.twilio_account_sid,
                    settings.twilio_auth_token
                )
                self.from_phone = settings.twilio_phone_number
        else:
            self.client = None
    
    def send_otp(self, to_phone: str, otp_code: str) -> bool:
        """
        Send OTP code via SMS.
        
        Args:
            to_phone: Recipient phone number (E.164 format)
            otp_code: The OTP code to send
        
        Returns:
            True if sent successfully, False otherwise
        """
        if not self.client:
            logger.warning(f"SMS not configured. OTP for {to_phone}: {otp_code}")
            return False
        
        try:
            message = self.client.messages.create(
                body=f"Your Puldon verification code is: {otp_code}. Valid for 5 minutes.",
                from_=self.from_phone,
                to=to_phone
            )
            
            logger.info(f"SMS sent to {to_phone}. SID: {message.sid}")
            return True
            
        except TwilioRestException as e:
            logger.error(f"Failed to send SMS to {to_phone}: {e}")
            return False


# Singleton instance
_sms_service: Optional[SMSService] = None


def get_sms_service() -> SMSService:
    """Get or create SMS service instance."""
    global _sms_service
    if _sms_service is None:
        _sms_service = SMSService()
    return _sms_service
```

#### Step 7: Update Auth Endpoint

Update `app/api/auth.py`:

```python
from app.core.sms import get_sms_service

@router.post("/signin/request-otp", response_model=OTPResponse)
async def request_signin_otp(request: SignInRequestOTP):
    """
    Request an OTP code for sign in.
    
    In development: Returns OTP in response
    In production: Sends OTP via SMS
    """
    db = get_supabase_client()
    sms_service = get_sms_service()
    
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
        
        # Try to send SMS
        sms_sent = sms_service.send_otp(request.phone_number, otp_code)
        
        # In development mode, return the OTP in response
        if settings.app_env == "development":
            return OTPResponse(
                message=f"OTP sent to {request.phone_number}",
                otp_code=otp_code  # Include OTP for testing
            )
        else:
            # In production, don't include OTP in response
            if sms_sent:
                return OTPResponse(
                    message=f"OTP sent to {request.phone_number}"
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to send OTP. Please try again."
                )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error requesting OTP: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send OTP"
        )
```

#### Step 8: Test

```bash
# Restart your server
cd /root/fintech
source venv/bin/activate
pip install twilio
pkill -f uvicorn
nohup python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 > uvicorn.log 2>&1 &

# Test SMS sending
curl -k -X POST https://151.245.140.91/auth/signin/request-otp \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "YOUR_REAL_PHONE_NUMBER"}'

# Check your phone for SMS!
```

---

### Option 2: AWS SNS (If using AWS)

**Pricing:** $0.00645 per SMS  
**Setup:** More complex, requires AWS account

```python
import boto3

class SMSService:
    def __init__(self):
        self.sns_client = boto3.client(
            'sns',
            aws_access_key_id=settings.aws_access_key,
            aws_secret_access_key=settings.aws_secret_key,
            region_name=settings.aws_region
        )
    
    def send_otp(self, to_phone: str, otp_code: str) -> bool:
        try:
            self.sns_client.publish(
                PhoneNumber=to_phone,
                Message=f"Your Puldon verification code is: {otp_code}",
                MessageAttributes={
                    'AWS.SNS.SMS.SMSType': {
                        'DataType': 'String',
                        'StringValue': 'Transactional'
                    }
                }
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send SMS: {e}")
            return False
```

---

### Option 3: Firebase Phone Auth (For Mobile Apps)

If you're building mobile apps, use Firebase:
- Handles SMS sending automatically
- Handles verification automatically
- More expensive but easier to integrate

---

## Cost Comparison

| Provider | Cost per SMS | Free Trial | Setup Difficulty |
|----------|--------------|------------|------------------|
| **Twilio** | $0.0075 | $15 credit | Easy ⭐⭐⭐⭐⭐ |
| **AWS SNS** | $0.00645 | Free tier | Medium ⭐⭐⭐ |
| **MessageBird** | $0.0165 | €10 credit | Easy ⭐⭐⭐⭐ |
| **Firebase** | $0.01 | Free tier | Easy (mobile) ⭐⭐⭐⭐ |

## Recommendation

**For Development:** 
- Keep current approach (OTP in response)
- No setup needed, works great for testing

**For Production:**
1. **Use Twilio** (easiest, cheapest, most reliable)
2. Budget ~$0.01 per user sign-in
3. 1000 SMS = ~$7.50
4. Start with free $15 credit

## Testing Without SMS (Current Approach)

The current approach is **perfectly fine** for:
- ✅ Development and testing
- ✅ Demo purposes
- ✅ Internal use
- ✅ When you control the users

Just make sure to:
1. Remove `otp_code` from response in production
2. Or keep it only when `app_env=development`

## Security Note

**Never expose OTP codes in production responses!** The current code already handles this:

```python
if settings.app_env == "development":
    return OTPResponse(
        message=f"OTP sent to {request.phone_number}",
        otp_code=otp_code  # Only in development!
    )
else:
    return OTPResponse(
        message=f"OTP sent to {request.phone_number}"
        # No otp_code in production
    )
```

## Summary

**Current Status:**
- ✅ OTP generation works
- ✅ OTP verification works
- ✅ Returns OTP in response for testing
- ❌ Does not send actual SMS

**To Add SMS Sending:**
1. Sign up for Twilio (free $15)
2. Follow steps above (~15 minutes)
3. Update environment variables
4. Test with your phone number
5. Deploy to production

**Cost:** Very low - $7.50 per 1000 messages with Twilio

---

Need help setting this up? Let me know and I can walk you through it! 🚀

