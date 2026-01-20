# OAuth Integration - Quick Reference

## 🚀 Get Started in 5 Minutes

### 1. Setup
```powershell
.\SETUP.bat
```

### 2. Get Credentials
```
Google: https://console.cloud.google.com
Discord: https://discord.com/developers
```

### 3. Configure `.env`
```env
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
DISCORD_CLIENT_ID=...
DISCORD_CLIENT_SECRET=...
```

### 4. Run
```powershell
uvicorn app.main:app --reload --port 8000
```

### 5. Test
```
http://localhost:8000 → Click OAuth buttons
```

---

## 🔐 OAuth Flow

```
User clicks button → Redirects to provider → User authorizes 
→ Redirects back → Backend creates/links account → Returns JWT
```

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| `app/auth.py` | `get_or_create_oauth_user()` function |
| `app/main.py` | OAuth callback endpoints |
| `frontend/app.js` | OAuth handlers |
| `.env` | OAuth credentials |
| `OAUTH_SETUP.md` | Full setup guide |

---

## 🔌 API Endpoints

```
GET  /api/auth/google/login           → Get Google OAuth URL
GET  /api/auth/discord/login          → Get Discord OAuth URL
POST /api/auth/google/callback        → Handle Google callback
POST /api/auth/discord/callback       → Handle Discord callback
```

---

## ✨ Features

- ✅ Google & Discord login
- ✅ Automatic account creation
- ✅ Account linking (same email = same account)
- ✅ JWT authentication
- ✅ Dark mode UI
- ✅ Role-based access
- ✅ Audit logging

---

## 🆘 Troubleshooting

| Issue | Solution |
|-------|----------|
| "OAuth not configured" | Add credentials to `.env` |
| "Invalid token" | Verify OAuth provider settings |
| "CORS error" | Add CORS middleware to `main.py` |
| "User not created" | Check database and browser console |

---

## 📚 Documentation

- `README.md` - Main documentation
- `OAUTH_SETUP.md` - Detailed OAuth setup
- `IMPLEMENTATION.md` - What was implemented
- `SETUP.bat` - Automated Windows setup

---

## 🏗️ Project Structure

```
nocturne_tasks/
├── app/
│   ├── auth.py           ← OAuth logic here
│   ├── main.py           ← OAuth endpoints here
│   ├── models.py
│   ├── schemas.py
│   └── database.py
├── frontend/
│   ├── app.js            ← OAuth handlers here
│   ├── api.js
│   ├── index.html
│   └── styles.css        ← OAuth button styles here
├── .env                  ← Add credentials here
├── OAUTH_SETUP.md        ← Read this!
└── SETUP.bat             ← Run this!
```

---

## 🔑 Environment Variables

```env
# Google
GOOGLE_CLIENT_ID=abc123...
GOOGLE_CLIENT_SECRET=xyz789...
GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/google/callback

# Discord
DISCORD_CLIENT_ID=abc123...
DISCORD_CLIENT_SECRET=xyz789...
DISCORD_REDIRECT_URI=http://localhost:8000/api/auth/discord/callback

# Security
SECRET_KEY=your-secret-key-here
```

---

## 📋 User Roles

| Role | Permissions |
|------|------------|
| **Member** | View assigned tasks (default for OAuth) |
| **Admin** | Create & distribute tasks |
| **Owner** | Manage users, audit logs, everything |

---

## 🧪 Test Cases

```
1. Login with Google → Success
2. Login with Discord → Success
3. Same email (Google + Discord) → Linked to same account
4. New user creation → Automatic
5. Role-based access → Works correctly
```

---

## 📊 Database Schema

```sql
-- User table (relevant OAuth fields)
id INTEGER PRIMARY KEY
email VARCHAR UNIQUE
username VARCHAR UNIQUE
hashed_password VARCHAR NULL        ← NULL for OAuth users
auth_provider VARCHAR               ← "google", "discord", "local"
provider_id VARCHAR                 ← OAuth provider's user ID
role ENUM (owner, admin, member)
is_suspended BOOLEAN
```

---

## 🚢 Production Deployment

- [ ] Change `SECRET_KEY`
- [ ] Update OAuth redirect URIs to production domain
- [ ] Enable HTTPS
- [ ] Configure CORS for production
- [ ] Switch to PostgreSQL
- [ ] Set up monitoring
- [ ] Enable rate limiting
- [ ] Test all flows

---

## 📞 Quick Help

**Docs**: `OAUTH_SETUP.md`
**Setup**: `SETUP.bat`
**Status**: ✅ Ready to use

Need help? Check browser console (F12) and server logs!

---

**Last Updated**: January 14, 2026
