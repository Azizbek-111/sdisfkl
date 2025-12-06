# 🔐 Static OTP for Easy Testing

## ✅ Static OTP Enabled!

For easier development and testing, the OTP is now **static** in development mode.

## 🎯 The Static OTP Code

```
111111
```

**Always use:** `111111` (seven ones)

## 🧪 How to Use

### Step 1: Request OTP

```bash
curl -k -X POST https://151.245.140.91/auth/signin/request-otp \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "+1234567890"}'
```

**Response:**
```json
{
  "message": "OTP sent to +1234567890",
  "otp_code": "111111"
}
```

### Step 2: Verify OTP

```bash
curl -k -X POST https://151.245.140.91/auth/signin/verify-otp \
  -H "Content-Type: application/json" \
  -d '{
    "phone_number": "+1234567890",
    "otp": "111111"
  }'
```

**Response:**
```json
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer"
}
```

## 📱 In Your Mobile App / Frontend

### JavaScript / React Native

```javascript
// Step 1: Request OTP
const requestOTP = async (phoneNumber) => {
  const response = await fetch('https://151.245.140.91/auth/signin/request-otp', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ phone_number: phoneNumber })
  });
  
  const data = await response.json();
  console.log('OTP:', data.otp_code); // Will always be "111111"
  
  return data;
};

// Step 2: Verify OTP (user enters or auto-fill)
const verifyOTP = async (phoneNumber, otp = "111111") => {
  const response = await fetch('https://151.245.140.91/auth/signin/verify-otp', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      phone_number: phoneNumber,
      otp: otp  // Use "111111"
    })
  });
  
  const data = await response.json();
  
  // Store the token
  await AsyncStorage.setItem('auth_token', data.access_token);
  
  return data;
};

// Quick test - auto-fill OTP for development
const quickLogin = async (phoneNumber) => {
  await requestOTP(phoneNumber);
  await verifyOTP(phoneNumber, "111111");
  console.log('Logged in!');
};
```

### Python

```python
import requests

BASE_URL = "https://151.245.140.91"

# Request OTP
response = requests.post(
    f"{BASE_URL}/auth/signin/request-otp",
    json={"phone_number": "+1234567890"},
    verify=False
)
print(response.json())
# {'message': 'OTP sent to +1234567890', 'otp_code': '111111'}

# Verify OTP
response = requests.post(
    f"{BASE_URL}/auth/signin/verify-otp",
    json={
        "phone_number": "+1234567890",
        "otp": "111111"
    },
    verify=False
)
token = response.json()['access_token']
print(f"Token: {token}")
```

## 🎨 Development UI Tips

### Option 1: Auto-Fill OTP (Recommended)

```javascript
// Automatically fill OTP field after requesting
const handleRequestOTP = async () => {
  const response = await requestOTP(phoneNumber);
  
  // Auto-fill the OTP input
  setOtpValue(response.otp_code); // Sets "111111"
  
  // Or skip the input entirely in dev mode
  if (isDevelopment) {
    await verifyOTP(phoneNumber, "111111");
    navigateToDashboard();
  }
};
```

### Option 2: Display OTP on Screen

```jsx
// Show OTP for easy copy-paste
<Text>Development OTP: {otpCode}</Text>
<TextInput
  value={otpInput}
  placeholder="Enter OTP"
  defaultValue={otpCode} // Pre-fill
/>
```

### Option 3: Skip OTP Screen in Dev

```javascript
if (process.env.NODE_ENV === 'development') {
  // Auto-login with static OTP
  await requestOTP(phoneNumber);
  await verifyOTP(phoneNumber, "111111");
  navigateToDashboard();
} else {
  // Show OTP input screen
  navigateToOTPScreen();
}
```

## 🔄 Modes

### Development Mode (Current)

- **OTP:** Always `111111`
- **In Response:** Yes, OTP returned in API response
- **SMS Sent:** No
- **Purpose:** Easy testing without SMS costs

### Production Mode (Future)

When you set `app_env=production`:
- **OTP:** Random 6-digit code
- **In Response:** No (for security)
- **SMS Sent:** Yes (requires SMS provider setup)
- **Purpose:** Real authentication

## 🛠️ How It Works

The code checks the environment:

```python
# In app/core/auth.py
def generate_otp(length: int = 6) -> str:
    # Use static OTP in development for easy testing
    if settings.app_env == "development":
        return "111111"
    
    # Generate random OTP in production
    return ''.join([str(secrets.randbelow(10)) for _ in range(length)])
```

## 🔐 Security Note

**This is ONLY for development!**

- ✅ Safe for development/testing
- ✅ Makes testing 10x faster
- ❌ Do NOT use in production
- ❌ Change `app_env=production` before launch

## 📝 Summary

**What changed:**
- OTP is now always `111111` in development
- No more random codes to copy
- Faster testing workflow
- Still secure for production (random OTP when app_env=production)

**Benefits:**
- ✅ No need to copy-paste OTP every time
- ✅ Can auto-fill OTP in your app
- ✅ Faster development cycle
- ✅ No SMS costs during testing
- ✅ Easy to remember: `111111`

**Test it now:**
```bash
# Request OTP
curl -k -X POST https://151.245.140.91/auth/signin/request-otp \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "+1234567890"}'

# Verify with static OTP
curl -k -X POST https://151.245.140.91/auth/signin/verify-otp \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "+1234567890", "otp": "111111"}'
```

---

**Happy Testing! 🚀**

The static OTP `111111` will make your development workflow much smoother!

