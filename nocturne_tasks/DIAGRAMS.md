# OAuth Implementation Visual Guide

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (Browser)                       │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                    Login Page (index.html)                │  │
│  │  ┌──────────────────┐  ┌──────────────────┐             │  │
│  │  │  Local Login     │  │  OAuth Buttons   │             │  │
│  │  │  Email/Password  │  │  ┌────┐ ┌──────┐│             │  │
│  │  │                  │  │  │GGL │ │Discord││             │  │
│  │  └──────────────────┘  │  └────┘ └──────┘│             │  │
│  │                        │  handleGoogleLogin()           │  │
│  │                        │  handleDiscordLogin()          │  │
│  └────────────┬───────────────────────────────────┬────────┘  │
│               │                                   │            │
└───────────────┼───────────────────────────────────┼────────────┘
                │                                   │
                │ (local)                           │ (OAuth)
                │ email/password                    │ redirect to provider
                │                                   │
                ▼                                   ▼
        ┌──────────────────┐           ┌─────────────────────────┐
        │ Local DB Verify  │           │  Google/Discord Login   │
        │                  │           │  (OAuth Provider)       │
        └────────┬─────────┘           └────────────┬────────────┘
                 │                                   │
                 │ If valid                          │ If authorized
                 │                                   │
                 └───────────────────┬───────────────┘
                                     │
                                     ▼
        ┌────────────────────────────────────────────────┐
        │   Backend (FastAPI) OAuth Callback Handler    │
        │                                                │
        │  1. Receive token from OAuth provider         │
        │  2. Verify token validity                     │
        │  3. Fetch user info from provider             │
        │  4. Check if user exists in DB                │
        │     - If yes: Link provider if not linked    │
        │     - If no: Create new user                 │
        │  5. Generate JWT token                        │
        │                                               │
        └────────────────┬────────────────────────────────┘
                         │
                         ▼
        ┌────────────────────────────────────────────────┐
        │   Database (SQLite / PostgreSQL)              │
        │                                                │
        │  User Table:                                  │
        │  ├─ id (primary key)                         │
        │  ├─ email (unique)                           │
        │  ├─ username (unique)                        │
        │  ├─ hashed_password (NULL for OAuth)         │
        │  ├─ auth_provider (local/google/discord)     │
        │  ├─ provider_id (OAuth provider's user ID)   │
        │  ├─ role (owner/admin/member)                │
        │  ├─ is_active (boolean)                      │
        │  ├─ is_suspended (boolean)                   │
        │  └─ timestamps (created_at, updated_at)      │
        │                                               │
        └────────────────────────────────────────────────┘
                         │
                         ▼
        ┌────────────────────────────────────────────────┐
        │     Return JWT Token + User Info to Frontend   │
        │  {                                             │
        │    "access_token": "jwt...",                   │
        │    "token_type": "bearer",                     │
        │    "user": {                                   │
        │      "id": 1,                                  │
        │      "email": "user@example.com",              │
        │      "username": "username",                   │
        │      "role": "member",                         │
        │      "auth_provider": "google"                 │
        │    }                                           │
        │  }                                             │
        │                                               │
        └────────────┬────────────────────────────────────┘
                     │
                     ▼
        ┌────────────────────────────────────────────────┐
        │     Frontend Stores JWT in localStorage        │
        │     Redirects to Main App                       │
        │     Sets Authorization: Bearer <token>         │
        │                                                │
        │     ✅ User Authenticated!                     │
        │                                                │
        └────────────────────────────────────────────────┘
```

## 📊 OAuth Flow Diagram

```
START
  │
  ├─────────────────────────────────────────────┐
  │                                             │
  ▼                                             ▼
User Clicks                           User Clicks
"Google Login"                         "Discord Login"
  │                                             │
  ├─────────────────────────────────────────────┤
  │                                             │
  ▼                                             ▼
GET /api/auth/google/login        GET /api/auth/discord/login
  │                                             │
  ├─────────────────────────────────────────────┤
  │                                             │
  ▼                                             ▼
Return OAuth URL                   Return OAuth URL
+ Credentials                      + Credentials
  │                                             │
  ├─────────────────────────────────────────────┤
  │                                             │
  ▼                                             ▼
Redirect to                        Redirect to
accounts.google.com                discord.com/api/oauth2
  │                                             │
  ├─────────────────────────────────────────────┤
  │                                             │
  ▼                                             ▼
User Logs In                       User Logs In
& Authorizes                       & Authorizes
  │                                             │
  ├─────────────────────────────────────────────┤
  │                                             │
  ▼                                             ▼
OAuth Provider Returns             OAuth Provider Returns
Authorization Code                 Authorization Code
  │                                             │
  ├─────────────────────────────────────────────┤
  │                                             │
  ▼                                             ▼
Redirect to                        Redirect to
/api/auth/google/callback          /api/auth/discord/callback
with code parameter                with code parameter
  │                                             │
  ├─────────────────────────────────────────────┤
  │                                             │
  ▼                                             ▼
handleOAuthCallback()              handleOAuthCallback()
  │                                             │
  ├─────────────────────────────────────────────┤
  │                                             │
  ▼                                             ▼
POST /api/auth/google/callback    POST /api/auth/discord/callback
{ token: access_token }            { token: access_token }
  │                                             │
  ├─────────────────────────────────────────────┤
  │                                             │
  ▼                                             ▼
Backend Gets User Info             Backend Gets User Info
from Google                        from Discord
  │                                             │
  ├─────────────────────────────────────────────┤
  │                                             │
  ▼                                             ▼
get_or_create_oauth_user()        get_or_create_oauth_user()
  │                                             │
  ├─────────────────────────────────────────────┤
  │                                             │
  ▼                                             ▼
Check if user exists               Check if user exists
by email                           by email
  │                                             │
  ├──────────────────┬──────────────────────────┤
  │                  │                          │
  ▼                  ▼                          ▼
Exists            Exists              Not Found
& Linked          & Not Linked            │
  │                  │                    ▼
  │                  │              CREATE new user
  │                  │                    │
  │                  ▼                    │
  │            LINK provider              │
  │            to existing user           │
  │                  │                    │
  └──────────┬───────┴────────────────────┘
             │
             ▼
      Get or Create
         User
             │
             ▼
    Create JWT Token
             │
             ▼
   Return to Frontend
             │
             ▼
   Store in localStorage
             │
             ▼
   Authenticate User
             │
             ▼
      ✅ SUCCESS
             │
             ▼
          END
```

## 🔄 Account Linking Process

```
Scenario: User wants to link multiple OAuth providers

Step 1: User creates account with Google (email: john@example.com)
        Database:
        ├─ id: 1
        ├─ email: john@example.com
        ├─ username: john
        ├─ auth_provider: "google"
        ├─ provider_id: "google_123"
        └─ hashed_password: NULL

Step 2: User logs out, clicks "Login with Discord"
        Uses same email: john@example.com

Step 3: Backend checks: User with john@example.com exists!

Step 4: Backend checks: Is Discord already linked?
        NO → Link it!

Step 5: Database updated:
        ├─ id: 1
        ├─ email: john@example.com
        ├─ username: john
        ├─ auth_provider: "discord"  ← Changed!
        ├─ provider_id: "discord_456"  ← Changed!
        └─ hashed_password: NULL

Step 6: User logged in with same account
        ✅ Account successfully linked!

Note: Last provider used updates the auth_provider field
      But all linking records are maintained in the account
```

## 📈 User Creation Flow

```
First-time OAuth User

Frontend sends:
POST /api/auth/google/callback
{ token: "access_token" }

Backend receives:
  1. Validates token with Google
  2. Gets user info:
     {
       "id": "google_123",
       "email": "newuser@example.com",
       "name": "New User",
       "picture": "..."
     }

  3. Queries database:
     SELECT * FROM users WHERE email = "newuser@example.com"
     → No result found

  4. Creates new user:
     INSERT INTO users (
       email: "newuser@example.com",
       username: "newuser",        ← Derived from name
       auth_provider: "google",
       provider_id: "google_123",
       role: "member",             ← Default role
       hashed_password: NULL       ← OAuth users have no password
     )

  5. Returns JWT token
  6. Frontend logs user in

Result:
  ✅ New user account created
  ✅ OAuth provider linked
  ✅ User authenticated
  ✅ Audit log created
```

## 🔐 Security Flow

```
┌──────────────────────────────────────────────────┐
│         OAuth Provider Security Measures         │
│                                                  │
│  1. Client Secret (kept on backend only)        │
│  2. HTTPS requirement                           │
│  3. Redirect URI validation                      │
│  4. Token expiration (short-lived)               │
│  5. Scope limitations (email, profile)           │
│  6. User authorization prompt                    │
└──────────────────────────────────────────────────┘
                     │
                     ▼
┌──────────────────────────────────────────────────┐
│         Our Backend Security Measures            │
│                                                  │
│  1. Validate token with OAuth provider          │
│  2. Verify JWT signature                        │
│  3. Check token expiration                      │
│  4. Hash sensitive data                         │
│  5. SQL injection prevention (SQLAlchemy ORM)   │
│  6. CORS configuration                          │
│  7. Rate limiting (can be added)                │
│  8. Audit logging                               │
└──────────────────────────────────────────────────┘
                     │
                     ▼
┌──────────────────────────────────────────────────┐
│       Frontend Security Measures                 │
│                                                  │
│  1. JWT stored in localStorage                  │
│  2. HTTPS requirement (production)               │
│  3. XSS protection (by default in modern JS)    │
│  4. CSRF tokens (can be added)                  │
│  5. No sensitive data in localStorage           │
│  6. Secure header handling                      │
└──────────────────────────────────────────────────┘
```

## 🎯 Role-Based Access After OAuth Login

```
User Logs In with Google/Discord
         │
         ▼
get_or_create_oauth_user()
         │
         ▼
New User?
│        │
│        └─→ Create with role: "member"
│
└─→ Existing User
           │
           ▼
        Return User
           │
           ▼
Check Role:
│
├─→ owner
│   ├─ Manage users
│   ├─ View audit logs
│   ├─ View all tasks
│   ├─ Delete tasks
│   └─ Change roles
│
├─→ admin
│   ├─ Create tasks
│   ├─ Assign tasks
│   ├─ View all tasks
│   └─ Update tasks
│
└─→ member (default for OAuth)
    ├─ View assigned tasks
    ├─ Update own tasks
    └─ Cannot manage users
```

---

**Visual Guide Complete** ✅
**Last Updated**: January 14, 2026
