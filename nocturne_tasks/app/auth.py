from datetime import datetime, timedelta
from typing import Optional
import jwt
import os
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from dotenv import load_dotenv
import httpx
from google.oauth2 import id_token
from google.auth.transport import requests

from app.database import get_db
from app.models import User, UserRole

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "nocturne-secret-key-change-in-prod")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Google OAuth Config
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)) -> User:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if user.is_suspended:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account suspended")
    return user

def require_role(*roles: UserRole):
    async def role_checker(current_user: User = Depends(get_current_user)):
        if current_user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return current_user
    return role_checker

# ===== OAUTH HELPERS =====
async def get_or_create_oauth_user(provider: str, user_info: dict, db: Session) -> User:
    """Get or create user from OAuth provider."""
    email = user_info.get('email')
    provider_id = user_info.get('sub') or user_info.get('id')
    
    if not email or not provider_id:
        raise ValueError(f"Missing required OAuth fields: email={email}, provider_id={provider_id}")
    
    # Check if user exists by email
    user = db.query(User).filter(User.email == email).first()
    
    if user:
        # Link OAuth if not already linked
        if not user.provider_id or user.auth_provider != provider:
            user.provider_id = provider_id
            user.auth_provider = provider
            db.commit()
        return user
    
    # Create new user from OAuth
    base_username = user_info.get('name') or user_info.get('username') or email.split('@')[0]
    
    # Ensure username is unique by appending numbers if needed
    username = base_username
    counter = 1
    while db.query(User).filter(User.username == username).first():
        username = f"{base_username}{counter}"
        counter += 1
    
    new_user = User(
        email=email,
        username=username,
        auth_provider=provider,
        provider_id=provider_id,
        hashed_password=None,  # OAuth users don't have passwords
        role=UserRole.MEMBER
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

# ===== GOOGLE OAUTH =====
async def verify_google_token(token: str) -> dict:
    """Verify Google OAuth token and return user info."""
    try:
        request = requests.Request()
        idinfo = id_token.verify_oauth2_token(token, request, GOOGLE_CLIENT_ID)
        return idinfo
    except ValueError as e:
        raise HTTPException(status_code=401, detail=f"Invalid Google token: {str(e)}")

async def google_login(token: str, db: Session) -> dict:
    """Handle Google OAuth login."""
    user_info = await verify_google_token(token)
    user = await get_or_create_oauth_user("google", user_info, db)
    access_token = create_access_token(data={"sub": user.id})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.id,
        "email": user.email,
        "username": user.username
    }
