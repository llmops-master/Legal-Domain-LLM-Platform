"""Multi-format document processor for legal documents"""

import logging
import hashlib
from pathlib import Path
from typing import Optional, Dict, Tuple
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class DocumentProcessor(ABC):
    """Abstract base for document processing"""
    
    @abstractmethod
    def extract_text(self, file_path: str) -> str:
        pass
    
    @abstractmethod
    def extract_metadata(self, file_path: str) -> Dict:
        pass

class PDFProcessor(DocumentProcessor):
    """PDF document processor"""
    
    def extract_text(self, file_path: str) -> str:
        try:
            import PyPDF2
            text = []
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    page_text = page.extract_text()
                    text.append(page_text)
            return "\n".join(text)
        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            return ""
    
    def extract_metadata(self, file_path: str) -> Dict:
        try:
            import PyPDF2
            metadata = {"pages": 0}
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                metadata["pages"] = len(reader.pages)
            return metadata
        except Exception as e:
            logger.error(f"Metadata extraction failed: {e}")
            return {}

class DOCXProcessor(DocumentProcessor):
    """DOCX document processor"""
    
    def extract_text(self, file_path: str) -> str:
        try:
            from docx import Document
            doc = Document(file_path)
            return "\n".join([para.text for para in doc.paragraphs])
        except Exception as e:
            logger.error(f"DOCX extraction failed: {e}")
            return ""
    
    def extract_metadata(self, file_path: str) -> Dict:
        try:
            from docx import Document
            doc = Document(file_path)
            return {"paragraphs": len(doc.paragraphs)}
        except Exception as e:
            logger.error(f"Metadata extraction failed: {e}")
            return {}

class TXTProcessor(DocumentProcessor):
    """Plain text document processor"""
    
    def extract_text(self, file_path: str) -> str:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.error(f"TXT extraction failed: {e}")
            return ""
    
    def extract_metadata(self, file_path: str) -> Dict:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            return {"lines": len(contentplit("\n"))}
        except Exception as e:
            logger.error(f"Metadata extraction failed: {e}")
            return {}

class DocumentProcessorFactory:
    """Factory for creating appropriate document processors"""
    
    processors = {
        "pdf": PDFProcessor,
        "docx": DOCXProcessor,
        "txt": TXTProcessor,
    }
    
    @classmethod
    def create(cls, file_path: str) -> Optional[DocumentProcessor]:
        extension = Path(file_path).suffix.lower().strip(".")
        processor_class = cls.processors.get(extension)
        if processor_class:
            return processor_class()
        logger.error(f"No processor for {extension}")
        return None

def compute_content_hash(content: str) -> str:
    """Compute SHA-256 hash of document content"""
    return hashlib.sha256(content.encode()).hexdigest()

def process_document(file_path: str) -> Tuple[str, Dict, str]:
    """Process document and return text, metadata, and hash"""
    processor = DocumentProcessorFactory.create(file_path)
    if not processor:
        return "", {}, ""
    
    text = processor.extract_text(file_path)
    metadata = processor.extract_metadata(file_path)
    content_hash = compute_content_hash(text)
    
    return text, metadata, content_hash
