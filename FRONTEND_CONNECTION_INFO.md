# 🔌 Puldon API - Frontend Connection Info

## 📡 API Base URL
```
https://151.245.140.91
```

## 🧪 Quick Test
Open this URL in your browser to see the interactive API documentation:
```
https://151.245.140.91/docs
```

You should see a Swagger UI with all available endpoints.

## 📱 Update Your App Configuration

### React Native
```typescript
// config.ts or constants.ts
export const API_BASE_URL = 'https://151.245.140.91';
```

### iOS (Swift)
```swift
// Config.swift or Constants.swift
struct Config {
    static let apiBaseURL = "https://151.245.140.91"
}
```

### Android (Kotlin)
```kotlin
// Config.kt or Constants.kt
object Config {
    const val API_BASE_URL = "https://151.245.140.91"
}
```

### Flutter
```dart
// config.dart
const String apiBaseUrl = 'https://151.245.140.91';

// For development/testing - configure Dio to handle self-signed certificates
import 'package:dio/dio.dart';
import 'package:dio/io.dart';
import 'dart:io';

class ApiClient {
  static Dio createDio() {
    final dio = Dio(BaseOptions(
      baseUrl: apiBaseUrl,
      connectTimeout: Duration(seconds: 10),
      receiveTimeout: Duration(seconds: 10),
      headers: {
        'Content-Type': 'application/json',
      },
    ));
    
    // For development only - bypass SSL verification
    // Remove this for production!
    (dio.httpClientAdapter as IOHttpClientAdapter).createHttpClient = () {
      final client = HttpClient();
      client.badCertificateCallback = (cert, host, port) => true;
      return client;
    };
    
    return dio;
  }
}

// Usage:
// final dio = ApiClient.createDio();
// final response = await dio.get('/dashboard');
```

## 🔑 Authentication Flow

### 1. Sign Up (First Time Users)
```http
POST https://151.245.140.91/auth/signup
Content-Type: application/json

{
  "phone_number": "+1234567890",
  "full_name": "John Doe",
  "gender": "male",
  "date_of_birth": "1990-01-15",
  "email": "john@example.com"
}
```

### 2. Request OTP
```http
POST https://151.245.140.91/auth/signin/request-otp
Content-Type: application/json

{
  "phone_number": "+1234567890"
}
```

**Response:**
```json
{
  "message": "OTP sent to +1234567890",
  "otp_code": "123456"  // Only in development mode
}
```

### 3. Verify OTP & Get Token
```http
POST https://151.245.140.91/auth/signin/verify-otp
Content-Type: application/json

{
  "phone_number": "+1234567890",
  "otp": "123456"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### 4. Use Token in Requests
```http
GET https://151.245.140.91/dashboard
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

## 💬 Chat Example

### Send Message to AI
```http
POST https://151.245.140.91/chat
Authorization: Bearer {your_token}
Content-Type: application/json

{
  "message": "I just spent $42 on groceries",
  "thread_id": null
}
```

**Response:**
```json
{
  "reply": "Got it! I've recorded $42.00 for groceries.",
  "thread_id": "thread_abc123",
  "tool_calls": ["add_expense"]
}
```

### Continue Conversation
```http
POST https://151.245.140.91/chat
Authorization: Bearer {your_token}
Content-Type: application/json

{
  "message": "How much have I spent this month?",
  "thread_id": "thread_abc123"
}
```

## 📊 Get Dashboard Data
```http
GET https://151.245.140.91/dashboard
Authorization: Bearer {your_token}
```

**Response:**
```json
{
  "net_worth": 50000.00,
  "not_invested_money": 15000.00,
  "insights": [
    "Your grocery spending is 15% higher than last month",
    "You're on track to meet your savings goal"
  ],
  "sectors": [...]
}
```

## 🎯 Goals Endpoints

### List Goals
```http
GET https://151.245.140.91/goals
Authorization: Bearer {your_token}
```

### Create Goal
```http
POST https://151.245.140.91/goals
Authorization: Bearer {your_token}
Content-Type: application/json

{
  "name": "Emergency Fund",
  "icon": "💰",
  "description": "Save for emergencies",
  "total_contribution": 10000,
  "current_contribution": 2000,
  "deadline": "2025-12-31",
  "color": "#4CAF50",
  "monthly_recurring_contribution": 500
}
```

## 📚 Complete Documentation

See these files for more details:
- **MOBILE_INTEGRATION_GUIDE.md** - Complete API reference with all endpoints
- **MOBILE_DEVELOPER_README.md** - Developer guide with code examples
- **Puldon_API.postman_collection.json** - Import into Postman for testing

## 🐛 Troubleshooting

### "CERTIFICATE_VERIFY_FAILED" or SSL Handshake Error
This happens because the server uses a self-signed SSL certificate. Here are your options:

#### Option 1: Use HTTP Instead (Quick Test Only)
⚠️ **Not recommended for production - no encryption!**
```dart
const String apiBaseUrl = 'http://151.245.140.91';
```

#### Option 2: Configure Dio to Accept Self-Signed Certificate (Development Only)
⚠️ **Only use for development/testing!**

```dart
import 'package:dio/dio.dart';
import 'package:dio/io.dart';
import 'dart:io';

Dio createDio() {
  final dio = Dio(BaseOptions(
    baseUrl: 'https://151.245.140.91',
    connectTimeout: Duration(seconds: 10),
    receiveTimeout: Duration(seconds: 10),
  ));
  
  // WARNING: This disables SSL verification - only for development!
  (dio.httpClientAdapter as IOHttpClientAdapter).createHttpClient = () {
    final client = HttpClient();
    client.badCertificateCallback = (X509Certificate cert, String host, int port) {
      return true; // Accept all certificates
    };
    return client;
  };
  
  return dio;
}
```

#### Option 3: Add Certificate Pinning (Most Secure)
For production apps, use certificate pinning:

1. Get the server's certificate:
```bash
openssl s_client -connect 151.245.140.91:443 -showcerts < /dev/null 2>/dev/null | openssl x509 -outform PEM > server_cert.pem
```

2. Add the certificate to your Flutter app:
   - Place `server_cert.pem` in `assets/certificates/`
   - Update `pubspec.yaml`:
```yaml
flutter:
  assets:
    - assets/certificates/server_cert.pem
```

3. Configure Dio to use the certificate:
```dart
import 'package:flutter/services.dart' show rootBundle;

Future<Dio> createSecureDio() async {
  final dio = Dio(BaseOptions(
    baseUrl: 'https://151.245.140.91',
  ));
  
  final certData = await rootBundle.load('assets/certificates/server_cert.pem');
  final certBytes = certData.buffer.asUint8List();
  
  (dio.httpClientAdapter as IOHttpClientAdapter).createHttpClient = () {
    final client = HttpClient(context: SecurityContext()
      ..setTrustedCertificatesBytes(certBytes));
    return client;
  };
  
  return dio;
}
```

#### Option 4: Get a Proper SSL Certificate (Best for Production)
Use Let's Encrypt to get a free, trusted SSL certificate. This requires a domain name (not just an IP).

**Recommendation for now:** Use **Option 1** (HTTP) or **Option 2** (bypass SSL) for testing. For production, implement **Option 3** or **Option 4**.

### "Network request failed" or "Connection refused"
- **Check:** Is the API URL correct? `https://151.245.140.91`
- **Test:** Open https://151.245.140.91/docs in browser
- **iOS Simulator:** Use the IP address, not localhost
- **Android Emulator:** Use `http://10.0.2.2:8000` for localhost, or the IP for external

### "401 Unauthorized"
- **Issue:** Missing or invalid token
- **Fix:** Get new token via sign-in flow

### "CORS Error" (Web only)
- **Status:** CORS is already enabled on the backend
- **If still occurring:** Contact backend team

## 📞 Need Help?

Contact the backend team if you encounter issues!

## ✅ Integration Checklist

- [ ] Tested /docs endpoint in browser
- [ ] Imported Postman collection
- [ ] Tested sign up flow in Postman
- [ ] Tested sign in flow in Postman
- [ ] Got access token successfully
- [ ] Tested authenticated endpoint (dashboard)
- [ ] Updated API base URL in app code
- [ ] Tested from mobile app/simulator
- [ ] Implemented token storage (secure)
- [ ] Implemented error handling

---

**Happy coding! 🚀**
