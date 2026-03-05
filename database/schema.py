"""
Database schema definitions for Legal Domain LLM Platform
"""

from datetime import datetime
from enum import Enum
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, Float, ForeignKey, Table, Enum as SQLEnum, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()

# Enums
class UserRole(str, Enum):
    ADMIN = "admin"
    LAWYER = "lawyer"
    PARALEGAL = "paralegal"
    REVIEWER = "reviewer"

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

class FeedbackType(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    CORRECTION = "correction"

# Tables
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True)
    username = Column(String(255), unique=True, index=True)
    full_name = Column(String(255))
    hashed_password = Column(String(255))
    role = Column(SQLEnum(UserRole), default=UserRole.PARALEGAL)
    organization_id = Column(Integer, ForeignKey("organizations.id"))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    projects = relationship("Project", back_populates="owner")
    feedback = relationship("Feedback", back_populates="user")
    annotations = relationship("Annotation", back_populates="user")

class Organization(Base):
    __tablename__ = "organizations"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, index=True)
    domain = Column(String(255), unique=True)
    max_users = Column(Integer, default=100)
    max_documents = Column(Integer, default=10000)
    features = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    
    users = relationship("User", backref="organization")

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), index=True)
    description = Column(Text)
    owner_id = Column(Integer, ForeignKey("users.id"))
    organization_id = Column(Integer, ForeignKey("organizations.id"))
    task_types = Column(JSON, default=[])  # List of TaskType
    jurisdictions = Column(JSON, default=[])  # List of jurisdiction codes
    practice_areas = Column(JSON, default=[])  # List of practice areas
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    owner = relationship("User", back_populates="projects")
    documents = relationship("Document", back_populates="project")
    models = relationship("Model", back_populates="project")
    annotations = relationship("Annotation", back_populates="project")

class Document(Base):
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    filename = Column(String(255))
    file_path = Column(String(512))  # S3/MinIO path
    file_type = Column(String(10))  # pdf, docx, txt
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.UPLOADED)
    jurisdiction = Column(String(255))
    practice_area = Column(String(255))
    document_type = Column(String(255))  # contract, ruling, statute, etc.
    content_hash = Column(String(64), unique=True, index=True)  # SHA-256
    file_size = Column(Integer)
    page_count = Column(Integer)
    is_synthetic = Column(Boolean, default=False)
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime)
    
    project = relationship("Project", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document")
    annotations = relationship("Annotation", back_populates="document")

class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"))
    chunk_index = Column(Integer)
    starting_page = Column(Integer)
    content = Column(Text)
    token_count = Column(Integer)
    embedding_id = Column(String(255))  # Reference to Qdrant
    chunk_hash = Column(String(64), unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    document = relationship("Document", back_populates="chunks")

class Model(Base):
    __tablename__ = "models"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    name = Column(String(255))
    base_model = Column(String(255))  # llama2-7b, llama2-13b, etc.
    version = Column(String(50))
    task_type = Column(SQLEnum(TaskType))
    jurisdictions = Column(JSON, default=[])
    fine_tuned = Column(Boolean, default=False)
    model_path = Column(String(512))  # S3/MinIO path
    parameters = Column(JSON, default={})
    accuracy = Column(Float)
    hallucination_rate = Column(Float)
    is_active = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    trained_at = Column(DateTime)
    last_deployed_at = Column(DateTime)
    
    project = relationship("Project", back_populates="models")
    inferences = relationship("Inference", back_populates="model")

class Inference(Base):
    __tablename__ = "inferences"
    
    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(Integer, ForeignKey("models.id"))
    query = Column(Text)
    response = Column(Text)
    latency_ms = Column(Integer)
    retrieved_chunks = Column(JSON, default=[])  # Chunk IDs
    confidence_score = Column(Float)
    tokens_used = Column(Integer)
    cost = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    model = relationship("Model", back_populates="inferences")
    feedback = relationship("Feedback", back_populates="inference")

class Feedback(Base):
    __tablename__ = "feedback"
    
    id = Column(Integer, primary_key=True, index=True)
    inference_id = Column(Integer, ForeignKey("inferences.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    type = Column(SQLEnum(FeedbackType))
    rating = Column(Integer)  # 1-5
    correction_text = Column(Text)
    is_used_for_training = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    inference = relationship("Inference", back_populates="feedback")
    user = relationship("User", back_populates="feedback")

class Annotation(Base):
    __tablename__ = "annotations"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"))
    project_id = Column(Integer, ForeignKey("projects.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    annotation_type = Column(String(255))  # clause, entity, risk_level, etc.
    content = Column(Text)
    start_offset = Column(Integer)
    end_offset = Column(Integer)
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    
    document = relationship("Document", back_populates="annotations")
    project = relationship("Project", back_populates="annotations")
    user = relationship("User", back_populates="annotations")

class TrainingDataset(Base):
    __tablename__ = "training_datasets"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255))
    version = Column(String(50))
    task_type = Column(SQLEnum(TaskType))
    size = Column(Integer)  # Number of examples
    synthetic_count = Column(Integer)
    real_count = Column(Integer)
    quality_score = Column(Float)
    path = Column(String(512))  # S3/MinIO path
    created_at = Column(DateTime, default=datetime.utcnow)

class ExternalConnector(Base):
    __tablename__ = "external_connectors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), index=True)  # e.g. imanager, relativity
    organization_id = Column(Integer, ForeignKey("organizations.id"))
    config = Column(JSON, default={})  # encrypted connection metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    organization = relationship("Organization", backref="connectors")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    action = Column(String(255))
    resource_type = Column(String(255))
    resource_id = Column(Integer)
    details = Column(JSON, default={})
    ip_address = Column(String(45))
    created_at = Column(DateTime, default=datetime.utcnow)
