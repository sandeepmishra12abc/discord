from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import timedelta
import os
import httpx

from app.database import engine, get_db, Base
from app.models import User, Task, UserRole, AuditLog
from app.schemas import UserCreate, UserLogin, UserResponse, TaskCreate, TaskUpdate, TaskResponse, AuditLogResponse
from app.auth import (
    hash_password, verify_password, create_access_token,
    get_current_user, require_role, ACCESS_TOKEN_EXPIRE_MINUTES,
    get_or_create_oauth_user
)

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Nocturne Tasks")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files (frontend)
import os
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
app.mount("/static", StaticFiles(directory=frontend_path), name="static")

# Serve frontend files at root
@app.get("/styles.css")
async def get_styles():
    return FileResponse(os.path.join(frontend_path, "styles.css"), media_type="text/css")

@app.get("/app.js")
async def get_app_js():
    return FileResponse(os.path.join(frontend_path, "app.js"), media_type="application/javascript")

@app.get("/api.js")
async def get_api_js():
    return FileResponse(os.path.join(frontend_path, "api.js"), media_type="application/javascript")

@app.get("/")
async def root():
    return FileResponse(os.path.join(frontend_path, "index.html"), media_type="text/html")

# ===== AUTH ENDPOINTS =====

@app.post("/api/auth/signup")
def signup(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user with local credentials."""
    if db.query(User).filter(User.email == user.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    if db.query(User).filter(User.username == user.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")
    
    db_user = User(
        email=user.email,
        username=user.username,
        hashed_password=hash_password(user.password),
        auth_provider="local",
        role=UserRole.MEMBER
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    access_token = create_access_token(data={"sub": db_user.id}, expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    return {"access_token": access_token, "token_type": "bearer", "user": UserResponse.from_orm(db_user)}

@app.post("/api/auth/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    """Login with email and password."""
    db_user = db.query(User).filter(User.email == user.email).first()
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if db_user.is_suspended:
        raise HTTPException(status_code=403, detail="Account suspended")
    
    access_token = create_access_token(data={"sub": db_user.id}, expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    return {"access_token": access_token, "token_type": "bearer", "user": UserResponse.from_orm(db_user)}

# ===== OAUTH ENDPOINTS =====

@app.get("/api/auth/google/login")
async def google_login_init():
    """Initialize Google OAuth flow."""
    from urllib.parse import urlencode
    
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
    REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/api/auth/google/callback")
    
    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "online"
    }
    
    return {
        "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "params": params
    }

@app.get("/api/auth/google/callback")
@app.post("/api/auth/google/callback")
async def google_callback(request: Request, code: str = None, db: Session = Depends(get_db)):
    """Handle Google OAuth callback - exchange code for token."""
    try:
        # Get code from query params (GET) or JSON body (POST)
        if not code:
            body = await request.json() if request.method == "POST" else {}
            code = body.get('code')
        
        if not code:
            raise HTTPException(status_code=400, detail="Missing authorization code")
        
        GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
        GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
        REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/api/auth/google/callback")
        
        # Exchange code for token
        async with httpx.AsyncClient() as client:
            token_response = await client.post(
                'https://oauth2.googleapis.com/token',
                data={
                    'code': code,
                    'client_id': GOOGLE_CLIENT_ID,
                    'client_secret': GOOGLE_CLIENT_SECRET,
                    'redirect_uri': REDIRECT_URI,
                    'grant_type': 'authorization_code'
                }
            )
            
            if token_response.status_code != 200:
                raise HTTPException(status_code=400, detail="Failed to exchange code for token")
            
            token_data = token_response.json()
            id_token = token_data.get('id_token')
            
            # Verify ID token and get user info
            userinfo_response = await client.get(
                'https://www.googleapis.com/oauth2/v1/userinfo',
                headers={'Authorization': f'Bearer {token_data.get("access_token")}'}
            )
            
            if userinfo_response.status_code != 200:
                raise HTTPException(status_code=400, detail="Failed to get user info")
            
            user_info = userinfo_response.json()
        
        # Create or get user
        user = await get_or_create_oauth_user("google", user_info, db)
        access_token = create_access_token(data={"sub": user.id})
        
        # Return an HTML page that stores the token and redirects
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authenticating...</title>
        </head>
        <body>
            <script>
                localStorage.setItem('token', '{access_token}');
                window.location.href = '/';
            </script>
            <p>Authenticating... Please wait.</p>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content)
    except Exception as e:
        error_msg = str(e)
        # Return error page
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authentication Error</title>
        </head>
        <body>
            <h1>Authentication Failed</h1>
            <p>Error: {error_msg}</p>
            <a href="/">Go back to login</a>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content, status_code=400)

@app.get("/api/auth/discord/login")
async def discord_login_init():
    """Initialize Discord OAuth flow."""
    from urllib.parse import urlencode
    
    DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID")
    REDIRECT_URI = os.getenv("DISCORD_REDIRECT_URI", "http://localhost:8000/api/auth/discord/callback")
    
    params = {
        "client_id": DISCORD_CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": "identify email",
        "prompt": "none"
    }
    
    return {
        "auth_url": "https://discord.com/api/oauth2/authorize",
        "params": params
    }

@app.get("/api/auth/discord/callback")
@app.post("/api/auth/discord/callback")
async def discord_callback(request: Request, code: str = None, db: Session = Depends(get_db)):
    """Handle Discord OAuth callback - exchange code for token."""
    try:
        # Get code from query params (GET) or JSON body (POST)
        if not code:
            body = await request.json() if request.method == "POST" else {}
            code = body.get('code')
        
        if not code:
            raise HTTPException(status_code=400, detail="Missing authorization code")
        
        DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID")
        DISCORD_CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET")
        REDIRECT_URI = os.getenv("DISCORD_REDIRECT_URI", "http://localhost:8000/api/auth/discord/callback")
        
        # Exchange code for token
        async with httpx.AsyncClient() as client:
            token_response = await client.post(
                'https://discord.com/api/v10/oauth2/token',
                data={
                    'code': code,
                    'client_id': DISCORD_CLIENT_ID,
                    'client_secret': DISCORD_CLIENT_SECRET,
                    'redirect_uri': REDIRECT_URI,
                    'grant_type': 'authorization_code'
                }
            )
            
            if token_response.status_code != 200:
                error_data = token_response.json()
                raise HTTPException(status_code=400, detail=f"Failed to exchange code for token: {error_data}")
            
            token_data = token_response.json()
            access_token_discord = token_data.get('access_token')
            
            # Get user info from Discord
            userinfo_response = await client.get(
                'https://discord.com/api/v10/users/@me',
                headers={'Authorization': f'Bearer {access_token_discord}'}
            )
            
            if userinfo_response.status_code != 200:
                raise HTTPException(status_code=400, detail="Failed to get user info from Discord")
            
            user_info = userinfo_response.json()
        
        # Create or get user
        user = await get_or_create_oauth_user("discord", user_info, db)
        access_token = create_access_token(data={"sub": user.id})
        
        # Return an HTML page that stores the token and redirects
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authenticating...</title>
        </head>
        <body>
            <script>
                localStorage.setItem('token', '{access_token}');
                window.location.href = '/';
            </script>
            <p>Authenticating... Please wait.</p>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content)
    
    except HTTPException as e:
        error_msg = e.detail if isinstance(e.detail, str) else str(e.detail)
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authentication Failed</title>
        </head>
        <body>
            <h1>Authentication Failed</h1>
            <p>Error: {error_msg}</p>
            <a href="/">Go back to login</a>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content, status_code=400)
        access_token = create_access_token(
            data={"sub": db_user.id},
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": UserResponse.from_orm(db_user)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Discord auth failed: {str(e)}")

@app.get("/api/auth/google/login")
async def google_login():
    """Initiate Google OAuth flow."""
    return {
        "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "params": {
            "client_id": os.getenv('GOOGLE_CLIENT_ID'),
            "redirect_uri": os.getenv('GOOGLE_REDIRECT_URI'),
            "response_type": "code",
            "scope": "openid email profile",
            "access_type": "offline"
        }
    }

@app.get("/api/auth/discord/login")
async def discord_login():
    """Initiate Discord OAuth flow."""
    return {
        "auth_url": "https://discord.com/api/oauth2/authorize",
        "params": {
            "client_id": os.getenv('DISCORD_CLIENT_ID'),
            "redirect_uri": os.getenv('DISCORD_REDIRECT_URI'),
            "response_type": "code",
            "scope": "identify email",
            "prompt": "none"
        }
    }

@app.get("/api/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    """Get current user profile."""
    return UserResponse.from_orm(current_user)

# ===== TASK ENDPOINTS =====

@app.post("/api/tasks")
def create_task(task: TaskCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create a new task (Owner/Admin only)."""
    if current_user.role not in [UserRole.OWNER, UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Only Owner/Admin can create tasks")
    
    db_task = Task(
        title=task.title,
        description=task.description,
        urgency=task.urgency,
        created_by=current_user.id,
        assigned_to=task.assigned_to,
        due_date=task.due_date
    )
    db.add(db_task)
    
    # Log action
    audit = AuditLog(user_id=current_user.id, action="create_task", details=f"Created task: {task.title}")
    db.add(audit)
    db.commit()
    db.refresh(db_task)
    return TaskResponse.from_orm(db_task)

@app.get("/api/tasks")
def list_tasks(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Get tasks based on role:
    - Owner: all tasks
    - Admin: all tasks
    - Member: only assigned to them
    """
    if current_user.role == UserRole.OWNER or current_user.role == UserRole.ADMIN:
        tasks = db.query(Task).all()
    else:
        tasks = db.query(Task).filter(Task.assigned_to == current_user.id).all()
    
    return [TaskResponse.from_orm(t) for t in tasks]

@app.put("/api/tasks/{task_id}")
def update_task(task_id: int, update: TaskUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update task (Owner/Admin/assigned Member)."""
    db_task = db.query(Task).filter(Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Check permissions
    is_creator = db_task.created_by == current_user.id
    is_assigned = db_task.assigned_to == current_user.id
    is_admin = current_user.role in [UserRole.OWNER, UserRole.ADMIN]
    
    if not (is_creator or is_assigned or is_admin):
        raise HTTPException(status_code=403, detail="Cannot update this task")
    
    if update.title:
        db_task.title = update.title
    if update.description is not None:
        db_task.description = update.description
    if update.urgency:
        db_task.urgency = update.urgency
    if update.status:
        db_task.status = update.status
    if update.assigned_to is not None:
        db_task.assigned_to = update.assigned_to
    if update.due_date:
        db_task.due_date = update.due_date
    
    audit = AuditLog(user_id=current_user.id, action="update_task", details=f"Updated task {task_id}")
    db.add(audit)
    db.commit()
    db.refresh(db_task)
    return TaskResponse.from_orm(db_task)

@app.get("/api/tasks/{task_id}")
def get_task(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get task details."""
    db_task = db.query(Task).filter(Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskResponse.from_orm(db_task)

@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int, current_user: User = Depends(require_role(UserRole.OWNER, UserRole.ADMIN)), db: Session = Depends(get_db)):
    """Delete task (Owner/Admin only)."""
    db_task = db.query(Task).filter(Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    db.delete(db_task)
    audit = AuditLog(user_id=current_user.id, action="delete_task", details=f"Deleted task {task_id}")
    db.add(audit)
    db.commit()
    return {"detail": "Task deleted"}

# ===== USER MANAGEMENT (OWNER ONLY) =====

@app.get("/api/users")
def list_users(current_user: User = Depends(require_role(UserRole.OWNER)), db: Session = Depends(get_db)):
    """Get all users (Owner only)."""
    users = db.query(User).all()
    return [UserResponse.from_orm(u) for u in users]

@app.put("/api/users/{user_id}/suspend")
def suspend_user(user_id: int, current_user: User = Depends(require_role(UserRole.OWNER)), db: Session = Depends(get_db)):
    """Suspend a user (Owner only)."""
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    db_user.is_suspended = True
    audit = AuditLog(user_id=current_user.id, action="suspend_user", details=f"Suspended user {user_id}")
    db.add(audit)
    db.commit()
    return {"detail": f"User {user_id} suspended"}

@app.put("/api/users/{user_id}/activate")
def activate_user(user_id: int, current_user: User = Depends(require_role(UserRole.OWNER)), db: Session = Depends(get_db)):
    """Reactivate a suspended user (Owner only)."""
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    db_user.is_suspended = False
    audit = AuditLog(user_id=current_user.id, action="activate_user", details=f"Activated user {user_id}")
    db.add(audit)
    db.commit()
    return {"detail": f"User {user_id} activated"}

@app.put("/api/users/{user_id}/role")
def change_user_role(user_id: int, role: str, current_user: User = Depends(require_role(UserRole.OWNER)), db: Session = Depends(get_db)):
    """Change user role (Owner only)."""
    if role not in ["owner", "admin", "member"]:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    db_user.role = UserRole(role)
    audit = AuditLog(user_id=current_user.id, action="change_role", details=f"Changed user {user_id} role to {role}")
    db.add(audit)
    db.commit()
    return {"detail": f"User {user_id} role changed to {role}"}

@app.delete("/api/users/{user_id}")
def delete_user(user_id: int, current_user: User = Depends(require_role(UserRole.OWNER)), db: Session = Depends(get_db)):
    """Delete a user (Owner only)."""
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    db.delete(db_user)
    audit = AuditLog(user_id=current_user.id, action="delete_user", details=f"Deleted user {user_id}")
    db.add(audit)
    db.commit()
    return {"detail": f"User {user_id} deleted"}

# ===== AUDIT LOGS (OWNER ONLY) =====

@app.get("/api/audit-logs")
def get_audit_logs(current_user: User = Depends(require_role(UserRole.OWNER)), db: Session = Depends(get_db)):
    """Get all audit logs (Owner only)."""
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return [AuditLogResponse.from_orm(log) for log in logs]

# ===== SERVE FRONTEND =====

@app.get("/")
def serve_index():
    """Serve the main HTML."""
    frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html")
    return FileResponse(frontend_path)
