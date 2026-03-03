"""Database module for Legal Domain LLM Platform"""

from .schema import (
    Base,
    User,
    Organization,
    Project,
    Document,
    DocumentChunk,
    Model,
    Inference,
    Feedback,
    Annotation,
    TrainingDataset,
    AuditLog,
    UserRole,
    DocumentStatus,
    TaskType,
    FeedbackType,
)

__all__ = [
    "Base",
    "User",
    "Organization",
    "Project",
    "Document",
    "DocumentChunk",
    "Model",
    "Inference",
    "Feedback",
    "Annotation",
    "TrainingDataset",
    "AuditLog",
    "UserRole",
    "DocumentStatus",
    "TaskType",
    "FeedbackType",
]
