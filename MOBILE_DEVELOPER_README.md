# 📱 Puldon Mobile Developer Guide

Welcome! This guide will help you connect your mobile app to the Puldon backend.

## 📦 What You Need

1. **MOBILE_INTEGRATION_GUIDE.md** - Complete API documentation with examples for iOS, Android, and React Native
2. **Puldon_API.postman_collection.json** - Import this into Postman for easy API testing
3. **Backend running** - Make sure the backend is accessible at the provided URL

## 🚀 Quick Start (5 minutes)

### Step 1: Import Postman Collection

1. Open Postman
2. Click **Import** → Select `Puldon_API.postman_collection.json`
3. Collection will be imported with all endpoints ready to test

### Step 2: Test the API

1. In Postman, go to **Authentication** → **Sign Up**
2. Click **Send** (uses default test data)
3. Go to **Sign In - Request OTP** → Click **Send**
4. Check the response - you'll see the OTP code (in dev mode)
5. Go to **Sign In - Verify OTP** → Click **Send**
   - The access token will be automatically saved to the `access_token` variable
6. Now test any authenticated endpoint (Dashboard, Goals, etc.)

### Step 3: Read the Integration Guide

Open **MOBILE_INTEGRATION_GUIDE.md** and find:
- Complete API reference with all endpoints
- Request/response examples for every API call
- Error handling guidelines
- Code examples for:
  - iOS (Swift)
  - Android (Kotlin)
  - React Native (TypeScript)

## 📚 Key Files

| File | Purpose |
|------|---------|
| `MOBILE_INTEGRATION_GUIDE.md` | Complete API documentation |
| `Puldon_API.postman_collection.json` | Postman collection for testing |
| `http://localhost:8000/docs` | Interactive Swagger UI (when backend running) |
| `http://localhost:8000/app` | Web UI reference implementation |

## 🔑 Authentication Flow (Summary)

```
1. User enters phone number
   ↓
2. App calls: POST /auth/signin/request-otp
   ↓
3. Backend sends OTP (in dev mode, returns in response)
   ↓
4. User enters OTP code
   ↓
5. App calls: POST /auth/signin/verify-otp
   ↓
6. Backend returns JWT access token
   ↓
7. App stores token securely (Keychain/EncryptedSharedPreferences)
   ↓
8. All subsequent requests include: Authorization: Bearer <token>
```

## 🎯 Essential Endpoints for Mobile App

### Must-Have Endpoints

1. **Authentication**
   - `POST /auth/signup` - Register new user
   - `POST /auth/signin/request-otp` - Request OTP
   - `POST /auth/signin/verify-otp` - Verify OTP & get token
   - `GET /auth/profile` - Get user profile

2. **Dashboard**
   - `GET /dashboard` - Main screen with net worth, insights, overview

3. **Goals**
   - `GET /goals` - List all goals (for goals list screen)
   - `GET /goals/{id}` - Goal details (for detail screen)
   - `POST /goals` - Create goal
   - `PUT /goals/{id}` - Update goal
   - `DELETE /goals/{id}` - Delete goal

4. **Chat**
   - `POST /chat` - Send message to AI
   - `GET /chat/history/{thread_id}` - Load chat history
   - `POST /chat/clear` - Clear chat

5. **Expenses**
   - `POST /expenses` - Add expense
   - `GET /expenses` - List expenses
   - `GET /expenses/summary` - Spending summary

### Nice-to-Have Endpoints

6. **Debts**
   - `POST /debts` - Add debt
   - `GET /debts/summary` - Debt summary

7. **Speech-to-Text**
   - `POST /chat/speech-to-text` - Convert audio to text (placeholder for now)

## 🧪 Testing Checklist

Use Postman to verify:

- [ ] Sign up works (creates user)
- [ ] Sign in flow works (request OTP → verify OTP → get token)
- [ ] Dashboard loads with authentication
- [ ] Can create a goal
- [ ] Can update a goal
- [ ] Can delete a goal
- [ ] Can list goals
- [ ] Can send chat messages
- [ ] Chat AI responds correctly
- [ ] Can add expenses
- [ ] Profile endpoints work
- [ ] Error responses are handled (401 for invalid token, etc.)

## 🔒 Security Requirements

### Token Storage

**iOS**: Use Keychain
```swift
import Security

// Save
let token = tokenData.data(using: .utf8)!
let query: [String: Any] = [
    kSecClass as String: kSecClassGenericPassword,
    kSecAttrAccount as String: "access_token",
    kSecValueData as String: token
]
SecItemAdd(query as CFDictionary, nil)

// Retrieve
let query: [String: Any] = [
    kSecClass as String: kSecClassGenericPassword,
    kSecAttrAccount as String: "access_token",
    kSecReturnData as String: true
]
var result: AnyObject?
SecItemCopyMatching(query as CFDictionary, &result)
```

**Android**: Use EncryptedSharedPreferences
```kotlin
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey

val masterKey = MasterKey.Builder(context)
    .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
    .build()

val sharedPreferences = EncryptedSharedPreferences.create(
    context,
    "secure_prefs",
    masterKey,
    EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
    EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
)

// Save
sharedPreferences.edit()
    .putString("access_token", token)
    .apply()

// Retrieve
val token = sharedPreferences.getString("access_token", null)
```

**React Native**: Use react-native-keychain
```typescript
import * as Keychain from 'react-native-keychain';

// Save
await Keychain.setGenericPassword('user', token, {
  service: 'puldon_token',
});

// Retrieve
const credentials = await Keychain.getGenericPassword({
  service: 'puldon_token',
});
const token = credentials.password;
```

## 🐛 Common Issues & Solutions

### Issue: "Could not validate credentials" (401)
**Solution**: Token expired or invalid. Prompt user to sign in again.

### Issue: "Phone number already registered" (400)
**Solution**: User should use sign in flow instead of sign up.

### Issue: "Invalid or expired OTP code" (401)
**Solution**: OTP expired (5 min limit) or wrong code. User should request new OTP.

### Issue: CORS errors in testing
**Solution**: Backend already has CORS enabled for all origins in development. In production, specific origins will be configured.

## 📱 Recommended App Structure

```
Mobile App
├── Authentication
│   ├── Sign Up Screen
│   ├── Sign In Screen (Phone → OTP)
│   └── Profile Screen (view/edit)
│
├── Dashboard
│   └── Overview Screen (net worth, insights, sectors)
│
├── Goals
│   ├── Goals List Screen
│   ├── Goal Detail Screen
│   ├── Create Goal Screen
│   └── Edit Goal Screen
│
├── Chat
│   └── Chat Screen (with AI assistant)
│
└── Expenses (Optional)
    ├── Add Expense Screen
    └── Expense List Screen
```

## 🎨 UI/UX Considerations

### Goal Colors
Each goal has a `color` field (hex color like `#4CAF50`). Use this for:
- Progress bar color
- Goal card accent color
- Category indicators

### Goal Icons
Each goal has an `icon` field (emoji like `💰`, `🚗`, `✈️`). Display these prominently.

### Dashboard Insights
The `insights` array contains AI-generated financial advice. Display these as cards/tips.

### Chat Interface
- Store `thread_id` to maintain conversation context
- Display user messages on right (or appropriate side based on locale)
- Display assistant messages on left
- Show loading indicator while waiting for AI response

## 📞 Need Help?

1. **Check Swagger UI**: http://your-backend-url/docs
2. **Test in Postman**: Import the collection and test endpoints
3. **Read Integration Guide**: Complete API reference in MOBILE_INTEGRATION_GUIDE.md
4. **Contact Backend Team**: If you encounter backend issues

## ✅ Go-Live Checklist

Before releasing to production:

- [ ] Change API base URL from localhost to production URL
- [ ] Implement secure token storage (Keychain/EncryptedSharedPreferences)
- [ ] Handle token expiration gracefully
- [ ] Implement proper error handling for all API calls
- [ ] Add loading states for all network requests
- [ ] Test on poor network conditions
- [ ] Implement retry logic for failed requests
- [ ] Add offline mode (optional but recommended)
- [ ] Remove dev OTP auto-fill (production won't return OTP in response)
- [ ] Test with real SMS OTP flow
- [ ] Implement analytics/crash reporting
- [ ] Security audit of token handling
- [ ] Test on multiple devices/OS versions

## 🚀 Next Steps

1. Import Postman collection and test all endpoints
2. Read MOBILE_INTEGRATION_GUIDE.md thoroughly
3. Implement authentication flow in your app
4. Test with real user flow: sign up → sign in → use features
5. Implement main screens (Dashboard, Goals, Chat)
6. Coordinate with backend team for production deployment

---

**Happy Coding! 🎉**

If you have questions or need backend changes, contact the backend team.
