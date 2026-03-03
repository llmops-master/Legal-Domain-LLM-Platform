"""Qdrant vector database client"""

import logging
from typing import List, Dict, Optional
from .base import VectorDBClient

logger = logging.getLogger(__name__)

class QdrantClient(VectorDBClient):
    """Qdrant vector database client"""
    
    def __init__(self, url: str, api_key: Optional[str] = None):
        self.url = url
        self.api_key = api_key
        self.client = None
    
    def connect(self) -> bool:
        try:
            from qdrant_client import QdrantClient as QC
            self.client = QC(url=self.url, api_key=self.api_key)
            health = self.health_check()
            logger.info(f"Connected to Qdrant: {self.url}")
            return health
        except Exception as e:
            logger.error(f"Connection failed: {e}")
            return False
    
    def create_collection(self, name: str, vector_size: int) -> bool:
        try:
            from qdrant_client.models import Distance, VectorParams
            self.client.recreate_collection(
                collection_name=name,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
            )
            logger.info(f"Created collection: {name}")
            return True
        except Exception as e:
            logger.error(f"Collection creation failed: {e}")
            return False
    
    def insert(self, collection: str, vectors: List[List[float]], metadata: List[Dict]) -> bool:
        try:
            from qdrant_client.models import PointStruct
            points = [
                PointStruct(id=i, vector=vec, payload=meta)
                for i, (vec, meta) in enumerate(zip(vectors, metadata))
            ]
            self.client.upsert(collection_name=collection, points=points)
            logger.info(f"Inserted {len(points)} vectors")
            return True
        except Exception as e:
            logger.error(f"Insert failed: {e}")
            return False
    
    def search(self, collection: str, query_vector: List[float], top_k: int = 10) -> List[Dict]:
        try:
            results = self.client.search(collection_name=collection, query_vector=query_vector, limit=top_k)
            return [{"id": r.id, "score": r.score, "metadata": r.payload} for r in results]
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    def health_check(self) -> bool:
        try:
            self.client.get_collections()
            return True
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False
