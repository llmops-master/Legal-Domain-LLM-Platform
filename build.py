#!/usr/bin/env python3
"""
Automated build script for Legal Domain LLM Platform - Milestone 1
Creates all infrastructure and makes individual git commits
"""

import os
import subprocess
import hashlib
from pathlib import Path
from typing import Dict, List

class Colors:
    GREEN = '\033[92m'
    CYAN = '\033[96m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    END = '\033[0m'

def log(msg: str, level: str = "info"):
    colors = {"success": Colors.GREEN, "info": Colors.CYAN, "error": Colors.RED, "warn": Colors.YELLOW}
    print(f"[{level.upper()}] {colors.get(level, '')}{msg}{Colors.END}")

def run_git(cmd: str):
    """Run git command"""
    result = subprocess.run(f"git {cmd}", shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        log(f"Git error: {result.stderr}", "error")
    return result

def commit_file(file_path: str, message: str):
    """Add file and commit"""
    run_git(f"add {file_path}")
    result = run_git(f'commit -m "{message}"')
    if result.returncode == 0:
        log(f"✓ {message}", "success")
    return result.returncode == 0

# File templates and commits
FILES = [
    {
        "path": "database/db_connection.py",
        "content": open("database/db_connection.py").read() if Path("database/db_connection.py").exists() else "",
        "message": "db: Add PostgreSQL connection and session management",
    },
    {
        "path": "storage/s3_interface.py",
        "content": """\"\"\"S3-compatible object storage interface\"\"\"

import logging
from typing import Optional
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class StorageInterface(ABC):
    \"\"\"Abstract base for object storage\"\"\"
    
    @abstractmethod
    def upload_file(self, file_path: str, bucket: str, key: str) -> bool:
        pass
    
    @abstractmethod
    def download_file(self, bucket: str, key: str, file_path: str) -> bool:
        pass
    
    @abstractmethod
    def delete_file(self, bucket: str, key: str) -> bool:
        pass

class S3Storage(StorageInterface):
    \"\"\"AWS S3 storage implementation\"\"\"
    
    def __init__(self, access_key: str, secret_key: str, endpoint_url: str = None, region: str = "us-east-1"):
        import boto3
        self.client = boto3.client(
            "s3",
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            endpoint_url=endpoint_url,
            region_name=region,
        )
    
    def upload_file(self, file_path: str, bucket: str, key: str) -> bool:
        try:
            self.client.upload_file(file_path, bucket, key)
            logger.info(f"Uploaded {file_path} to s3://{bucket}/{key}")
            return True
        except Exception as e:
            logger.error(f"Upload failed: {e}")
            return False
""",
        "message": "storage: Add S3-compatible object storage interface",
    },
    {
        "path": "storage/__init__.py",
        "content": '"""Storage module for document persistence"""',
        "message": "storage: Add storage module init",
    },
    {
        "path": "data_pipeline/__init__.py",
        "content": '"""Data pipeline orchestration modules"""',
        "message": "data: Add data pipeline module init",
    },
    {
        "path": "vector_db/__init__.py",
        "content": '"""Vector database integrations"""',
        "message": "vector: Add vector database module init",
    },
    {
        "path": "embeddings/__init__.py",
        "content": '"""Embedding models and utilities"""',
        "message": "embed: Add embeddings module init",
    },
    {
        "path": "models/__init__.py",
        "content": '"""API models and schemas"""',
        "message": "models: Add models module init",
    },
    {
        "path": "config/__init__.py",
        "content": '"""Configuration module"""',
        "message": "config: Add config module init",
    },
]

def main():
    os.chdir(Path.cwd())
    log("Starting Milestone 1 Auto-Build", "info")
    
    # Create directories
    dirs = ["storage", "data_pipeline", "vector_db", "embeddings", "models", "config", "scripts", "docs"]
    for d in dirs:
        Path(d).mkdir(exist_ok=True)
    
    log(f"Created {len(dirs)} directories", "success")
    
    # Create and commit files
    committed = 0
    for file_spec in FILES:
        path = Path(file_spec["path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(file_spec["content"])
        
        if commit_file(file_spec["path"], file_spec["message"]):
            committed += 1
    
    log(f"Total commits: {committed}/{len(FILES)}", "success")

if __name__ == "__main__":
    main()
