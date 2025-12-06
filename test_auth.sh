#!/bin/bash
API_URL="http://151.245.140.91"
PHONE="+1234567890"

echo "🔐 Testing Puldon Authentication Flow"
echo "======================================"
echo ""

# Step 1: Sign up
echo "📝 Step 1: Sign Up"
SIGNUP_RESPONSE=$(curl -s -X POST "${API_URL}/auth/signup" \
  -H "Content-Type: application/json" \
  -d "{
    \"phone_number\": \"${PHONE}\",
    \"full_name\": \"Test User\",
    \"gender\": \"male\",
    \"date_of_birth\": \"1990-01-15\",
    \"email\": \"test@example.com\"
  }")

echo "Response: $SIGNUP_RESPONSE"
echo ""

# Step 2: Request OTP
echo "📱 Step 2: Request OTP"
OTP_RESPONSE=$(curl -s -X POST "${API_URL}/auth/signin/request-otp" \
  -H "Content-Type: application/json" \
  -d "{\"phone_number\": \"${PHONE}\"}")

echo "Response: $OTP_RESPONSE"
OTP_CODE=$(echo $OTP_RESPONSE | grep -o '"otp_code":"[^"]*"' | cut -d'"' -f4)
echo "🔢 OTP Code: $OTP_CODE"
echo ""

# Step 3: Verify OTP and get token
echo "✅ Step 3: Verify OTP & Get Token"
TOKEN_RESPONSE=$(curl -s -X POST "${API_URL}/auth/signin/verify-otp" \
  -H "Content-Type: application/json" \
  -d "{
    \"phone_number\": \"${PHONE}\",
    \"otp\": \"${OTP_CODE}\"
  }")

echo "Response: $TOKEN_RESPONSE"
TOKEN=$(echo $TOKEN_RESPONSE | grep -o '"access_token":"[^"]*"' | cut -d'"' -f4)
echo ""
echo "🎫 ACCESS TOKEN:"
echo "================================"
echo "$TOKEN"
echo "================================"
echo ""

# Step 4: Test authenticated endpoint
echo "🧪 Step 4: Test Token with Dashboard Endpoint"
DASHBOARD_RESPONSE=$(curl -s -X GET "${API_URL}/dashboard" \
  -H "Authorization: Bearer ${TOKEN}")

echo "Dashboard Response:"
echo "$DASHBOARD_RESPONSE" | jq '.' 2>/dev/null || echo "$DASHBOARD_RESPONSE"
echo ""
echo "✅ Authentication complete! Copy the token above to use in your app."
