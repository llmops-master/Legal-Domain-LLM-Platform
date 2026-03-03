"""Configuration and environment settings"""

from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    """Application settings"""
    
    # PostgreSQL
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/legal_llm"
    DATABASE_POOL_SIZE: int = 10
    
    # MinIO/S3
    STORAGE_PROVIDER: str = "minio"
    STORAGE_ENDPOINT: str = "localhost:9000"
    STORAGE_ACCESS_KEY: str = "minioadmin"
    STORAGE_SECRET_KEY: str = "minioadmin"
    
    # Vector Database
    VECTOR_DB_PROVIDER: str = "qdrant"
    VECTOR_DB_URL: str = "http://localhost:6333"
    VECTOR_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    VECTOR_EMBEDDING_DIMENSION: int = 384
    
    # Chunking
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    
    # Model Serving
    MODEL_SERVING_URL: str = "http://localhost:8080"
    MODEL_DEFAULT_TEMPERATURE: float = 0.7
    MODEL_MAX_TOKENS: int = 2000
    
    # Synthetic Data
    SYNTHETIC_GENERATOR_PROVIDER: str = "openai"
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    SYNTHETIC_MODEL: str = "gpt-4"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
