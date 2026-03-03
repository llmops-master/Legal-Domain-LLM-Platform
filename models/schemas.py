"""Pydantic models for API validation"""

from pydantic import BaseModel, Field, EmailStr
from typing import List, Dict, Optional
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    ADMIN = "admin"
    LAWYER = "lawyer"
    PARALEGAL = "paralegal"

class DocumentStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"

class TaskType(str, Enum):
    CLAUSE_EXTRACTION = "clause_extraction"
    QA = "qa"
    SUMMARIZATION = "summarization"
    DRAFTING = "drafting"

class UserCreate(BaseModel):
    email: EmailStr
    username: str
    full_name: str
    password: str
    role: UserRole = UserRole.PARALEGAL

class DocumentCreate(BaseModel):
    project_id: int
    filename: str
    jurisdiction: str
    practice_area: Optional[str] = None
    document_type: str
    metadata: Optional[Dict] = {}

class QueryRequest(BaseModel):
    query: str
    project_id: int
    model_id: int
    top_k: int = 10

class QueryResponse(BaseModel):
    query: str
    response: str
    confidence_score: float
    latency_ms: int
    created_at: datetime

class FeedbackCreate(BaseModel):
    inference_id: int
    type: str
    rating: int = Field(ge=1, le=5)
    correction_text: Optional[str] = None
