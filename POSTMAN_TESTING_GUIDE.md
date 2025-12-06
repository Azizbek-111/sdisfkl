# 📬 Postman Testing Guide - Complete Endpoint Testing

## 🎯 Goal
Test all 19 API endpoints to ensure everything works before your teammate integrates

---

## 📥 Step 1: Import Collection into Postman

### Option A: Using Postman Desktop App (Recommended)
1. **Download Postman** from https://www.postman.com/downloads/ (if not installed)
2. Open Postman
3. Click **Import** button (top left)
4. Drag and drop `Puldon_API.postman_collection.json` into the import window
5. Click **Import**

### Option B: Using Postman Web
1. Go to https://web.postman.co/
2. Click **Import** (top left)
3. Upload `Puldon_API.postman_collection.json`
4. Click **Import**

You should now see **"Puldon API"** collection in your left sidebar with 6 folders.

---

## ✅ Step 2: Verify Base URL

1. Click on the **Puldon API** collection name
2. Go to **Variables** tab
3. Verify `base_url` is set to: `http://151.245.140.91:8000`
4. If not, update it and click **Save**

---

## 🧪 Step 3: Test Endpoints in Order

### ✅ Phase 1: Authentication (MUST DO FIRST)

#### Test 1: Sign Up ✨
**Location:** Authentication → Sign Up

**What it does:** Creates a new user account

**Steps:**
1. Click **"Sign Up"**
2. Look at the request body (already filled with sample data)
3. Click **Send**

**Expected Response (200 OK):**
```json
{
  "success": true,
  "message": "User registered successfully. Please sign in to continue.",
  "user_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**✅ Success:** You see a user_id returned
**❌ Error:** If "Phone number already registered" → User already exists, that's OK! Continue to next step.

---

#### Test 2: Request OTP 📱
**Location:** Authentication → Sign In - Request OTP

**What it does:** Sends OTP code to user's phone (in dev mode, returns it in response)

**Steps:**
1. Click **"Sign In - Request OTP"**
2. Verify phone_number matches the one from Sign Up: `+1234567890`
3. Click **Send**

**Expected Response (200 OK):**
```json
{
  "message": "OTP sent to +1234567890",
  "otp_code": "123456"  // This is auto-saved!
}
```

**✅ Success:** You see an OTP code (6 digits)
**📝 Note:** The OTP is automatically saved to `{{dev_otp}}` variable for next step!

---

#### Test 3: Verify OTP & Get Token 🔑
**Location:** Authentication → Sign In - Verify OTP

**What it does:** Verifies OTP and returns access token

**Steps:**
1. Click **"Sign In - Verify OTP"**
2. Notice the OTP field shows `{{dev_otp}}` - this was auto-filled from previous step
3. Click **Send**

**Expected Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**✅ Success:** You receive an access_token
**📝 Note:** The token is automatically saved to `{{access_token}}` - all future requests will use this!

---

#### Test 4: Get Profile 👤
**Location:** Authentication → Get Profile

**What it does:** Gets the current user's profile information

**Steps:**
1. Click **"Get Profile"**
2. Click **Send** (token is auto-included)

**Expected Response (200 OK):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "phone_number": "+1234567890",
  "full_name": "John Doe",
  "email": "john@example.com",
  "gender": "male",
  "date_of_birth": "1990-01-15",
  "image_id": "avatar_1",
  "created_at": "2025-11-19T10:00:00Z"
}
```

**✅ Success:** You see your user profile
**❌ Error 401:** Token expired or invalid - go back to Test 2 and get new token

---

#### Test 5: Update Profile ✏️
**Location:** Authentication → Update Profile

**What it does:** Updates user profile information

**Steps:**
1. Click **"Update Profile"**
2. Modify the request body if you want (e.g., change full_name)
3. Click **Send**

**Expected Response (200 OK):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "full_name": "John Smith",
  "email": "johnsmith@example.com",
  ...
}
```

**✅ Success:** You see updated profile data

---

### ✅ Phase 2: Dashboard

#### Test 6: Get Dashboard 📊
**Location:** Dashboard → Get Dashboard

**What it does:** Gets financial overview with net worth, insights, etc.

**Steps:**
1. Click **"Get Dashboard"**
2. Click **Send**

**Expected Response (200 OK):**
```json
{
  "net_worth": 0.00,
  "not_invested_money": 0.00,
  "insights": [
    "You haven't set any financial goals yet. Start by creating your first goal!",
    "Track your expenses to get personalized insights."
  ],
  "sectors": []
}
```

**✅ Success:** You see dashboard data (may be empty initially)

---

### ✅ Phase 3: Goals

#### Test 7: List Goals 🎯
**Location:** Goals → List Goals

**What it does:** Gets all user's financial goals

**Steps:**
1. Click **"List Goals"**
2. Click **Send**

**Expected Response (200 OK):**
```json
[]
```
(Empty array initially - you haven't created goals yet)

**✅ Success:** You get an array (empty or with goals)

---

#### Test 8: Create Goal ➕
**Location:** Goals → Create Goal

**What it does:** Creates a new financial goal

**Steps:**
1. Click **"Create Goal"**
2. Review the sample data (Emergency Fund goal)
3. Click **Send**

**Expected Response (200 OK):**
```json
{
  "id": "goal_abc123",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Emergency Fund",
  "icon": "💰",
  "description": "Save for 6 months expenses",
  "total_contribution": 10000.00,
  "current_contribution": 2000.00,
  "deadline": "2025-12-31T23:59:59Z",
  "color": "#4CAF50",
  "monthly_recurring_contribution": 500.00,
  "progress": 20.0,
  "days_left": 42,
  "created_at": "2025-11-19T10:00:00Z"
}
```

**✅ Success:** You see the created goal with an ID
**📝 IMPORTANT:** Copy the `id` value (e.g., "goal_abc123") - you'll need it for next tests

---

#### Test 9: Get Goal Detail 🔍
**Location:** Goals → Get Goal Detail

**What it does:** Gets details of a specific goal

**Steps:**
1. Click **"Get Goal Detail"**
2. Look at the URL: `{{base_url}}/goals/{{goal_id}}`
3. You need to set the `goal_id` variable:
   - Click on **Puldon API** collection
   - Go to **Variables** tab
   - Set `goal_id` to the ID from Test 8 (e.g., "goal_abc123")
   - Click **Save**
4. Go back to "Get Goal Detail" and click **Send**

**Expected Response (200 OK):**
```json
{
  "id": "goal_abc123",
  "name": "Emergency Fund",
  "progress": 20.0,
  ...
}
```

**✅ Success:** You see the specific goal's details

---

#### Test 10: Update Goal ✏️
**Location:** Goals → Update Goal

**What it does:** Updates an existing goal

**Steps:**
1. Make sure `goal_id` variable is set (from Test 9)
2. Click **"Update Goal"**
3. Modify the request body (e.g., change current_contribution to 3000)
4. Click **Send**

**Expected Response (200 OK):**
```json
{
  "id": "goal_abc123",
  "name": "Updated Goal Name",
  "current_contribution": 3000.00,
  "progress": 30.0,
  ...
}
```

**✅ Success:** You see the updated goal

---

#### Test 11: Delete Goal (SKIP FOR NOW) 🗑️
**Location:** Goals → Delete Goal

**What to do:** SKIP this for now! We need the goal for dashboard testing.

**You can test this later after all other tests are done.**

---

### ✅ Phase 4: Chat (Most Important!) - ENHANCED SMART COACH

**🆕 NEW FEATURES:**
The chat now includes:
- **Proactive behavior** - AI suggests actions automatically
- **Memory system** - Remembers long-term facts about you
- **Context awareness** - Understands your full financial state
- **Clean, concise responses** - Short, actionable messages

#### Test 12: Send Message 💬
**Location:** Chat → Send Message

**What it does:** Sends a message to the AI and gets an intelligent, proactive response

**Steps:**
1. Click **"Send Message"**
2. Review the sample message: "Add an expense of $50 for groceries"
3. Click **Send**

**Expected Response (200 OK):**
```json
{
  "reply": "Recorded $50 for groceries.\n\nYou've spent $245 on groceries this month. Want me to set a monthly grocery budget?",
  "thread_id": "thread_abc123",
  "tool_calls": ["add_expense", "get_spending_summary"]
}
```

**✅ Success:** You get a reply from AI and a thread_id
**📝 IMPORTANT:** Copy the `thread_id` - you'll need it for next test

**Test Proactive Behavior (Try These Messages):**
1. **Debt mention:** "I have a debt of $2000"
   - Expected: AI asks if you want to add it to tracking
2. **Purchase intent:** "I want to buy a MacBook"
   - Expected: AI suggests creating a savings goal
3. **Spending report:** "I overspent this week"
   - Expected: AI offers to track patterns
4. **Travel planning:** "I'm traveling next month"
   - Expected: AI suggests setting up a travel budget
5. **Income received:** "I just got paid $3000"
   - Expected: AI suggests allocating across goals/expenses

**The AI should:**
- Understand implied actions, not just explicit commands
- Suggest relevant tools automatically
- Keep responses under 150 words
- Use clean formatting (no \n or escaped characters)

---

#### Test 13: Get Chat History 📜
**Location:** Chat → Get Chat History

**What it does:** Retrieves previous chat messages

**Steps:**
1. Set the `thread_id` variable:
   - Click on **Puldon API** collection
   - Go to **Variables** tab
   - Set `thread_id` to the ID from Test 12
   - Click **Save**
2. Click **"Get Chat History"**
3. Click **Send**

**Expected Response (200 OK):**
```json
{
  "messages": [
    {
      "role": "user",
      "content": "Add an expense of $50 for groceries",
      "timestamp": "2025-11-19T10:00:00Z"
    },
    {
      "role": "assistant",
      "content": "Got it! I've recorded $50.00 for groceries.",
      "timestamp": "2025-11-19T10:00:01Z"
    }
  ],
  "thread_id": "thread_abc123"
}
```

**✅ Success:** You see the chat history

---

#### Test 14: Clear Chat 🗑️
**Location:** Chat → Clear Chat

**What it does:** Clears all chat history for the user

**Steps:**
1. Click **"Clear Chat"**
2. Click **Send**

**Expected Response (200 OK):**
```json
{
  "message": "Chat history cleared successfully"
}
```

**✅ Success:** Chat is cleared

---

### ✅ Phase 5: Expenses

#### Test 15: Add Expense 💵
**Location:** Expenses → Add Expense

**What it does:** Manually adds an expense

**Steps:**
1. Click **"Add Expense"**
2. Review sample data: $50 groceries
3. Click **Send**

**Expected Response (200 OK):**
```json
{
  "id": "expense_123",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "amount": 50.00,
  "category": "groceries",
  "note": "Weekly shopping",
  "date": "2025-11-19T10:00:00Z"
}
```

**✅ Success:** Expense is created

---

#### Test 16: List Expenses 📋
**Location:** Expenses → List Expenses

**What it does:** Gets all user's expenses

**Steps:**
1. Click **"List Expenses"**
2. Click **Send**

**Expected Response (200 OK):**
```json
[
  {
    "id": "expense_123",
    "amount": 50.00,
    "category": "groceries",
    "note": "Weekly shopping",
    "date": "2025-11-19T10:00:00Z"
  },
  {
    "id": "expense_124",
    "amount": 50.00,
    "category": "groceries",
    "note": "Added via chat",
    "date": "2025-11-19T09:55:00Z"
  }
]
```

**✅ Success:** You see all expenses (from manual add + chat)

---

#### Test 17: Get Spending Summary 📊
**Location:** Expenses → Get Spending Summary

**What it does:** Gets spending summary by category

**Steps:**
1. Click **"Get Spending Summary"**
2. Click **Send**

**Expected Response (200 OK):**
```json
{
  "total_spent": 100.00,
  "period": "last_30d",
  "by_category": {
    "groceries": 100.00
  },
  "insights": [
    "Your top spending category is groceries at $100.00"
  ]
}
```

**✅ Success:** You see spending summary

---

### ✅ Phase 6: Debts

#### Test 18: Add Debt 💳
**Location:** Debts → Add Debt

**What it does:** Adds a debt/loan entry

**Steps:**
1. Click **"Add Debt"**
2. Review sample data: Chase Credit Card debt
3. Click **Send**

**Expected Response (200 OK):**
```json
{
  "id": "debt_123",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "creditor": "Chase Credit Card",
  "total_amount": 5000.00,
  "remaining_amount": 3500.00,
  "monthly_payment": 200.00,
  "due_date": 15,
  "created_at": "2025-11-19T10:00:00Z"
}
```

**✅ Success:** Debt is created

---

#### Test 19: Get Debt Summary 📊
**Location:** Debts → Get Debt Summary

**What it does:** Gets summary of all debts

**Steps:**
1. Click **"Get Debt Summary"**
2. Click **Send**

**Expected Response (200 OK):**
```json
{
  "total_debt": 3500.00,
  "monthly_payment": 200.00,
  "debts": [
    {
      "id": "debt_123",
      "creditor": "Chase Credit Card",
      "remaining_amount": 3500.00,
      "monthly_payment": 200.00,
      "due_date": 15
    }
  ]
}
```

**✅ Success:** You see debt summary

---

## 🎉 Completion Checklist

### ✅ All Tests Passed?

- [ ] Authentication (5 tests)
  - [ ] Sign Up
  - [ ] Request OTP
  - [ ] Verify OTP
  - [ ] Get Profile
  - [ ] Update Profile

- [ ] Dashboard (1 test)
  - [ ] Get Dashboard

- [ ] Goals (4 tests) - Skipped Delete for now
  - [ ] List Goals
  - [ ] Create Goal
  - [ ] Get Goal Detail
  - [ ] Update Goal

- [ ] Chat (3 tests)
  - [ ] Send Message
  - [ ] Get Chat History
  - [ ] Clear Chat

- [ ] Expenses (3 tests)
  - [ ] Add Expense
  - [ ] List Expenses
  - [ ] Get Spending Summary

- [ ] Debts (2 tests)
  - [ ] Add Debt
  - [ ] Get Debt Summary

**Total: 18 out of 19 endpoints tested** ✅

---

## 🐛 Common Issues & Solutions

### Issue 1: "Could not send request" or "Connection refused"
**Solution:**
- Check if backend is running: Open http://151.245.140.91:8000/docs in browser
- Verify `base_url` variable is correct: `http://151.245.140.91:8000`

### Issue 2: "401 Unauthorized" error
**Solution:**
- Your token expired or wasn't saved
- Go back to Authentication → Request OTP and redo steps 2-3
- Make sure "Verify OTP" step shows "Token saved successfully" in Console

### Issue 3: "404 Not Found" for goal/thread endpoints
**Solution:**
- You didn't set the `goal_id` or `thread_id` variable
- Go to Collection Variables and paste the ID you copied from previous test

### Issue 4: "Phone number already registered" in Sign Up
**Solution:**
- This is OK! The user already exists
- Just continue to "Request OTP" step

### Issue 5: Variables not auto-saving
**Solution:**
- Check Postman Console (View → Show Postman Console)
- Look for "Token saved successfully" or "OTP saved" messages
- If not appearing, manually copy values from responses to Variables tab

---

## 📊 Test Results Template

Send this to your teammate after testing:

```
✅ Postman Testing Complete - All Endpoints Working!

Backend URL: http://151.245.140.91:8000
Tested: 18/19 endpoints (skipped Delete Goal)

Results:
✅ Authentication: All 5 endpoints working
✅ Dashboard: Working
✅ Goals: 4/5 working (skipped delete)
✅ Chat: All 3 endpoints working
✅ Expenses: All 3 endpoints working
✅ Debts: All 2 endpoints working

Special Notes:
- OTP is returned in response (dev mode only)
- Token auto-saves and works across all authenticated endpoints
- Chat AI responds correctly and creates expenses
- All CRUD operations tested successfully

Ready for frontend integration!
```

---

## 🚀 Next Steps

After all tests pass:

1. **Export your environment** (optional):
   - Click on "Puldon API" collection
   - Click "..." → Export
   - Save as `Puldon_API_tested.postman_collection.json`

2. **Share with teammate:**
   - Send them the tested collection
   - Send them this testing guide
   - Confirm all endpoints are working

3. **Keep Postman handy:**
   - Use it to debug issues during frontend integration
   - Test new features as they're added
   - Verify data when something doesn't look right in the app

---

**Great job! Your API is ready for production! 🎉**
