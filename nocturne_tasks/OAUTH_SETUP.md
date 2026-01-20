# Google & Discord OAuth Integration Guide

This guide explains how to set up and link Google and Discord login to your Nocturne Tasks application.

## Overview

The OAuth integration allows users to sign up and log in using their Google or Discord accounts. Multiple OAuth providers can be linked to the same account if they use the same email address.

## Architecture

```
User clicks "Login with Google/Discord"
        ↓
Frontend redirects to OAuth provider
        ↓
User authorizes the app
        ↓
OAuth provider redirects back to app with auth code
        ↓
Backend exchanges code for access token
        ↓
Backend gets user info from OAuth provider
        ↓
Backend creates/links user account
        ↓
Backend returns JWT token to frontend
        ↓
Frontend stores JWT and logs user in
```

## Setup Instructions

### Step 1: Install Dependencies

Run the automated setup script:

```powershell
.\SETUP.bat
```

Or manually:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Step 2: Get Google OAuth Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project (or select existing)
3. Enable the **Google+ API**:
   - Click "APIs & Services" → "Library"
   - Search for "Google+ API"
   - Click "Enable"

4. Create OAuth 2.0 credentials:
   - Go to "APIs & Services" → "Credentials"
   - Click "Create Credentials" → "OAuth 2.0 Client ID"
   - Select "Web application"
   - Under "Authorized redirect URIs", add:
     ```
     http://localhost:8000/api/auth/google/callback
     ```
   - Click "Create"

5. Copy your **Client ID** and **Client Secret**

### Step 3: Get Discord OAuth Credentials

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application"
3. Name your application
4. Go to the **OAuth2** section
5. Under "Redirects", add:
   ```
   http://localhost:8000/api/auth/discord/callback
   ```
6. Copy your **Client ID** and **Client Secret** (click "Reset Secret" if needed)

### Step 4: Configure Environment Variables

Edit the `.env` file created during setup:

```env
# Google OAuth
GOOGLE_CLIENT_ID=your_google_client_id_here
GOOGLE_CLIENT_SECRET=your_google_client_secret_here
GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/google/callback

# Discord OAuth
DISCORD_CLIENT_ID=your_discord_client_id_here
DISCORD_CLIENT_SECRET=your_discord_client_secret_here
DISCORD_REDIRECT_URI=http://localhost:8000/api/auth/discord/callback

# JWT
SECRET_KEY=nocturne-secret-key-change-in-prod
```

### Step 5: Run the Application

```powershell
uvicorn app.main:app --reload --port 8000
```

Visit `http://localhost:8000` and test the OAuth buttons on the login page!

## How It Works

### Frontend Flow

1. User clicks "Login with Google" or "Login with Discord"
2. Frontend redirects to `GET /api/auth/google/login` or `GET /api/auth/discord/login`
3. Backend returns OAuth provider URL with credentials
4. Frontend redirects user to OAuth provider
5. User logs in and authorizes the app
6. OAuth provider redirects back with authorization code
7. Frontend sends authorization code to `POST /api/auth/google/callback` or `POST /api/auth/discord/callback`
8. Backend exchanges code for access token (using client secret)
9. Backend gets user info from OAuth provider
10. Backend creates/links user and returns JWT token
11. Frontend stores JWT and authenticates user

### Backend Flow

**`get_or_create_oauth_user()`** in `auth.py`:
- Checks if user with email already exists
- If yes: Links OAuth provider if not already linked
- If no: Creates new user with OAuth provider
- Both cases: Returns authenticated user

**Key Features:**
- ✅ Automatic account creation
- ✅ Account linking (same email from different providers = same account)
- ✅ OAuth users have no password (password field is nullable)
- ✅ All OAuth users default to "Member" role
- ✅ Audit logs track all OAuth logins

## API Endpoints

### OAuth Initiation
```
GET /api/auth/google/login
GET /api/auth/discord/login
```

Returns OAuth provider URL and required parameters.

### OAuth Callback
```
POST /api/auth/google/callback
POST /api/auth/discord/callback
```

Request body:
```json
{
  "token": "access_token_from_provider"
}
```

Response:
```json
{
  "access_token": "jwt_token",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "username": "username",
    "role": "member",
    "auth_provider": "google",
    "is_active": true,
    "is_suspended": false
  }
}
```

## Testing

### Test with Google
1. Click "Login with Google" on the login page
2. Log in with your Google account
3. Grant permissions
4. You should be redirected and logged in

### Test with Discord
1. Click "Login with Discord" on the login page
2. Log in with your Discord account
3. Authorize the app
4. You should be redirected and logged in

### Test Account Linking
1. Create a local account: `test@example.com` / password
2. Log out
3. Click "Login with Google"
4. Log in with Google account associated with same email
5. **Result**: Same account, but now has Google provider linked
6. Log out
7. Click "Login with Discord"
8. Use Discord account with same email
9. **Result**: Same account, now has both Google and Discord linked

## Troubleshooting

### "Missing token" Error
- Make sure the OAuth provider is returning an access token
- Check that redirect URI matches exactly in OAuth provider settings

### "Invalid Google/Discord token" Error
- Verify the access token is valid
- Check that credentials are correct in `.env`
- Ensure token hasn't expired

### CORS Issues
- Add CORS middleware to `main.py` if frontend is on different port:
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### "User not found" After Login
- Check database to ensure user was created
- Verify email was retrieved correctly from OAuth provider

## Deployment Notes

For production:

1. **Change SECRET_KEY** in `.env`
2. **Update redirect URIs** to production domain
3. **Enable HTTPS** (required by OAuth providers)
4. **Update OAuth provider settings** with production URLs
5. **Use environment variables** instead of `.env` file
6. **Enable CORS** for production domain only
7. **Set database** to PostgreSQL or production-grade DB
8. **Use API gateway** for rate limiting and security

## Database Structure

OAuth-related fields in `User` model:

```python
auth_provider = Column(String, default="local")  # "local", "google", "discord"
provider_id = Column(String, nullable=True)  # ID from OAuth provider
hashed_password = Column(String, nullable=True)  # NULL for OAuth users
```

## Files Modified

- `app/auth.py` - Added `get_or_create_oauth_user()` function
- `app/main.py` - Added OAuth callback endpoints
- `frontend/app.js` - Added `handleGoogleLogin()`, `handleDiscordLogin()`, `handleOAuthCallback()`
- `frontend/styles.css` - Added styling for OAuth buttons
- `frontend/index.html` - Added OAuth button elements
- `requirements.txt` - Added `authlib` and `starlette` dependencies
- `.env` - Created with OAuth configuration template

## Questions?

Refer to official documentation:
- [Google OAuth 2.0](https://developers.google.com/identity/protocols/oauth2)
- [Discord OAuth 2.0](https://discord.com/developers/docs/topics/oauth2)
- [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
