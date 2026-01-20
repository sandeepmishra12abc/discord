# Nocturne Tasks

Dark-mode task manager with role-based panels (Owner, Admin, Member).

## Features

- **Role-Based Access**
  - **Owner**: Full account management, audit logs, task overview
  - **Admin**: Create & distribute tasks to members
  - **Member**: View assigned tasks, update status

- **Dark Mode UI** with urgency-based color coding
  - 🟦 Low (Blue)
  - 🟨 Medium (Yellow)
  - 🟧 High (Orange)
  - 🔴 Critical (Red)

- **Authentication**
  - Local credentials (email/password)
  - **OAuth 2.0 Integration** (Google & Discord)
  - JWT-based sessions
  - Automatic account creation from OAuth providers

- **Task Management**
  - Create tasks with urgency levels
  - Assign to members via admins
  - Track status: Pending → In Progress → Completed
  - Sort by urgency, date, or status

- **Owner Features**
  - Manage all user accounts
  - Suspend/activate users
  - Change user roles
  - View audit logs

## Quick Start

### 1. Install Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure OAuth (Optional)

Create a `.env` file in the project root with your OAuth credentials:

```env
# Google OAuth
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/google/callback

# Discord OAuth
DISCORD_CLIENT_ID=your_discord_client_id
DISCORD_CLIENT_SECRET=your_discord_client_secret
DISCORD_REDIRECT_URI=http://localhost:8000/api/auth/discord/callback

# JWT
SECRET_KEY=your_secret_key_here
```

#### Get OAuth Credentials

**Google:**
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project
3. Enable Google+ API
4. Create OAuth 2.0 credentials (Web Application)
5. Add `http://localhost:8000/api/auth/google/callback` as authorized redirect URI
6. Copy Client ID and Secret to `.env`

**Discord:**
1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application
3. Go to OAuth2 → General
4. Add `http://localhost:8000/api/auth/discord/callback` as redirect URI
5. Copy Client ID and Secret to `.env`

### 3. Run Backend

```powershell
uvicorn app.main:app --reload --port 8000
```

### 4. Open Frontend

Visit `http://localhost:8000/` in your browser.

## Test Accounts

The app creates a basic data model. To populate test data:

1. Sign up with email/password via the UI
2. Create additional users
3. Use Owner role to manage accounts

## API Endpoints

### Auth
- `POST /api/auth/signup` - Register new user
- `POST /api/auth/login` - Login (returns JWT)
- `POST /api/auth/google/callback` - Google OAuth callback
- `POST /api/auth/discord/callback` - Discord OAuth callback
- `GET /api/auth/google/login` - Initiate Google OAuth flow
- `GET /api/auth/discord/login` - Initiate Discord OAuth flow
- `GET /api/auth/me` - Get current user

### Tasks
- `POST /api/tasks` - Create task (Admin/Owner only)
- `GET /api/tasks` - List tasks (filtered by role)
- `PUT /api/tasks/{id}` - Update task
- `DELETE /api/tasks/{id}` - Delete task (Admin/Owner only)

### User Management (Owner only)
- `GET /api/users` - List all users
- `PUT /api/users/{id}/suspend` - Suspend user
- `PUT /api/users/{id}/activate` - Reactivate user
- `PUT /api/users/{id}/role` - Change user role
- `DELETE /api/users/{id}` - Delete user

### Audit
- `GET /api/audit-logs` - View action logs (Owner only)

## Project Structure

```
nocturne_tasks/
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI app & endpoints
│   ├── models.py         # SQLAlchemy ORM models
│   ├── schemas.py        # Pydantic schemas
│   ├── auth.py           # JWT & auth utilities
│   └── database.py       # DB connection
├── frontend/
│   ├── index.html        # Main UI
│   ├── styles.css        # Dark mode styling
│   ├── app.js            # Client logic
│   └── api.js            # API client
├── requirements.txt      # Python dependencies
└── README.md
```

## Notes

- **Database**: SQLite (`dev.db`) for development
- **Auth**: JWT tokens stored in localStorage
- **OAuth**: Front-end OAuth flow with automatic user creation/linking
  - Users signing in with the same email via different OAuth providers will be linked to the same account
  - OAuth users don't need passwords
- **CORS**: Add CORS middleware if frontend runs on different port

## Future Enhancements

- Real OAuth integration (Google, Discord)
- WebSocket notifications for real-time updates
- Task comments & collaboration
- Email notifications
- Docker containerization
- Advanced reporting & analytics
