"""Embedding utilities for semantic search"""

import logging
import numpy as np
from typing import List

logger = logging.getLogger(__name__)

class EmbeddingService:
    """Service for managing embeddings"""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        from vector_db.base import EmbeddingModel
        self.model = EmbeddingModel(model_name)
        self.model.load()
    
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts"""
        return self.model.embed(texts)
    
    def embed_single(self, text: str) -> List[float]:
        """Embed single text"""
        embeddings = self.embed_texts([text])
        return embeddings[0] if embeddings else []
    
    def semantic_similarity(self, text1: str, text2: str) -> float:
        """Calculate cosine similarity"""
        emb1 = np.array(self.embed_single(text1))
        emb2 = np.array(self.embed_single(text2))
        
        if len(emb1) == 0 or len(emb2) == 0:
            return 0.0
        
        return float(np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2)))
