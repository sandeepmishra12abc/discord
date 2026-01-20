from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional
from app.models import UserRole, TaskUrgency, TaskStatus

class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    role: UserRole
    auth_provider: str
    is_active: bool
    is_suspended: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    urgency: TaskUrgency = TaskUrgency.MEDIUM
    assigned_to: Optional[int] = None
    due_date: Optional[datetime] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    urgency: Optional[TaskUrgency] = None
    status: Optional[TaskStatus] = None
    assigned_to: Optional[int] = None
    due_date: Optional[datetime] = None

class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    urgency: TaskUrgency
    status: TaskStatus
    created_by: int
    assigned_to: Optional[int]
    created_at: datetime
    updated_at: datetime
    due_date: Optional[datetime]
    
    class Config:
        from_attributes = True

class AuditLogResponse(BaseModel):
    id: int
    user_id: int
    action: str
    details: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True
