"""Environment setup and initialization"""

import os
from pathlib import Path

def setup_directories():
    """Create required directories"""
    dirs = [
        "logs",
        "data/raw",
        "data/processed",
        "models",
        "cache",
    ]
    for dir_name in dirs:
        Path(dir_name).mkdir(parents=True, exist_ok=True)

def setup_logging():
    """Configure logging"""
    import logging
    from config.settings import settings
    
    log_dir = Path(settings.LOG_FILE).parent
    log_dir.mkdir(parents=True, exist_ok=True)
    
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(settings.LOG_FILE),
            logging.StreamHandler()
        ]
    )

def initialize():
    """Initialize application"""
    setup_directories()
    setup_logging()
