"""Vector database base classes and interfaces"""

import logging
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class VectorDBClient(ABC):
    """Abstract base for vector database clients"""
    
    @abstractmethod
    def connect(self) -> bool:
        pass
    
    @abstractmethod
    def create_collection(self, name: str, vector_size: int) -> bool:
        pass
    
    @abstractmethod
    def insert(self, collection: str, vectors: List[List[float]], metadata: List[Dict]) -> bool:
        pass
    
    @abstractmethod
    def search(self, collection: str, query_vector: List[float], top_k: int = 10) -> List[Dict]:
        pass

class EmbeddingModel:
    """Base embedding model wrapper"""
    
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.model = None
    
    def load(self):
        """Load embedding model"""
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(self.model_name)
            logger.info(f"Loaded embedding model: {self.model_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False
    
    def embed(self, texts: List[str]) -> List[List[float]]:
        """Embed texts"""
        if not self.model:
            self.load()
        try:
            embeddings = self.model.encode(texts)
            return embeddings.tolist()
        except Exception as e:
            logger.error(f"Embedding failed: {e}")
            return []
