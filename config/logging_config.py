"""Logging configuration with PII redaction and ELK integration."""

import logging
import re
from typing import Optional
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk


class PIIRedactionFilter(logging.Filter):
    """Filter to redact PII from log messages."""
    
    PII_PATTERNS = [
        (r'\b\d{3}-\d{2}-\d{4}\b', '[SSN REDACTED]'),  # SSN
        (r'\b\d{4} \d{4} \d{4} \d{4}\b', '[CARD REDACTED]'),  # Credit card
        (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL REDACTED]'),  # Email
        (r'\b\d{10}\b', '[PHONE REDACTED]'),  # Phone
    ]
    
    def filter(self, record):
        if hasattr(record, 'msg'):
            record.msg = self.redact(record.msg)
        if hasattr(record, 'message'):
            record.message = self.redact(record.message)
        return True
    
    def redact(self, text: str) -> str:
        for pattern, replacement in self.PII_PATTERNS:
            text = re.sub(pattern, replacement, text)
        return text


class ElasticsearchHandler(logging.Handler):
    """Custom handler to send logs to Elasticsearch."""
    
    def __init__(self, es_host: str = "localhost", es_port: int = 9200, index: str = "legal-llm-logs"):
        super().__init__()
        self.es = Elasticsearch([f"http://{es_host}:{es_port}"])
        self.index = index
        self.buffer = []
        self.buffer_size = 10  # Send in batches
    
    def emit(self, record):
        log_entry = {
            "@timestamp": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        if record.exc_info:
            log_entry["exception"] = self.format(record)
        
        self.buffer.append(log_entry)
        if len(self.buffer) >= self.buffer_size:
            self.flush()
    
    def flush(self):
        if self.buffer:
            actions = [{"_index": self.index, "_source": entry} for entry in self.buffer]
            try:
                bulk(self.es, actions)
            except Exception as e:
                print(f"Failed to send logs to ES: {e}")
            self.buffer = []


def setup_logging(
    log_level: str = "INFO",
    es_host: Optional[str] = None,
    es_port: int = 9200,
    enable_pii_redaction: bool = True
) -> None:
    """Setup logging with PII redaction and optional ELK integration."""
    
    # Create logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    if enable_pii_redaction:
        console_handler.addFilter(PIIRedactionFilter())
    logger.addHandler(console_handler)
    
    # Elasticsearch handler if configured
    if es_host:
        es_handler = ElasticsearchHandler(es_host, es_port)
        es_handler.setFormatter(formatter)
        if enable_pii_redaction:
            es_handler.addFilter(PIIRedactionFilter())
        logger.addHandler(es_handler)