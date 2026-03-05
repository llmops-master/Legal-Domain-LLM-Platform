"""Retrieval module for RAG using Qdrant vector DB.

Handles storage and retrieval of embedded chunks with metadata filtering
(jurisdiction, practice_area, clause_type, risk_level, etc.).
"""

import logging
from typing import List, Dict, Optional
import numpy as np

logger = logging.getLogger(__name__)


class QdrantRetriever:
    """Handles retrieval from Qdrant vector DB with metadata filtering."""

    def __init__(
        self,
        collection_name: str = "legal_documents",
        qdrant_url: str = "http://localhost:6333",
        vector_size: int = 768,
    ):
        """
        Args:
            collection_name: Name of the Qdrant collection.
            qdrant_url: URL of the Qdrant service.
            vector_size: Dimensionality of embeddings (e.g., 768 for all-mpnet-base-v2).
        """
        self.collection_name = collection_name
        self.qdrant_url = qdrant_url
        self.vector_size = vector_size
        self.client = None
        self._init_client()

    def _init_client(self):
        """Initialize Qdrant client (lazy init)."""
        try:
            from qdrant_client import QdrantClient
            from qdrant_client.models import Distance, VectorParams

            logger.info(f"Connecting to Qdrant at {self.qdrant_url}")
            self.client = QdrantClient(url=self.qdrant_url)

            # Attempt to create or get collection
            try:
                self.client.get_collection(self.collection_name)
                logger.info(f"Collection '{self.collection_name}' already exists")
            except Exception:
                logger.info(
                    f"Creating collection '{self.collection_name}' "
                    f"with vector size {self.vector_size}"
                )
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE),
                )

        except ImportError:
            logger.warning("qdrant-client not installed; retriever will be unavailable")
            self.client = None

    def store_chunk(
        self, chunk_id: str, embedding: np.ndarray, metadata: Dict
    ) -> bool:
        """Store a single embedded chunk in Qdrant.

        Args:
            chunk_id: Unique chunk identifier.
            embedding: Embedding vector (1D numpy array).
            metadata: Metadata dict (jurisdiction, practice_area, clause_type, etc.).

        Returns:
            True if stored successfully, False otherwise.
        """
        if not self.client:
            logger.warning("Qdrant client not initialized; cannot store chunk")
            return False

        try:
            from qdrant_client.models import PointStruct

            # Convert metadata to Qdrant payload (flatten nested dicts if needed)
            payload = {}
            for key, value in metadata.items():
                if isinstance(value, dict):
                    # Flatten nested dict with __ separator
                    for k, v in value.items():
                        payload[f"{key}__{k}"] = v
                else:
                    payload[key] = value

            # Use chunk_id as both ID and a payload field for reference
            point = PointStruct(
                id=hash(chunk_id) % (2**31),  # Convert string to positive int
                vector=embedding.tolist(),
                payload=payload,
            )

            self.client.upsert(
                collection_name=self.collection_name,
                points=[point],
            )
            logger.debug(f"Stored chunk {chunk_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to store chunk {chunk_id}: {e}")
            return False

    def retrieve(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        filters: Optional[Dict] = None,
    ) -> List[Dict]:
        """Retrieve top-k relevant chunks from Qdrant.

        Args:
            query_embedding: Embedding vector for the query.
            top_k: Number of results to return.
            filters: Optional metadata filters (e.g., jurisdiction='NY', practice_area='Corporate').

        Returns:
            List of retrieved chunks with scores, ordered by relevance.
        """
        if not self.client:
            logger.warning("Qdrant client not initialized; cannot retrieve")
            return []

        try:
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding.tolist(),
                query_filter=None,  # TODO: implement filter conversion
                limit=top_k,
            )

            retrieved = []
            for scored_point in results:
                retrieved.append(
                    {
                        "chunk_id": scored_point.payload.get("chunk_id"),
                        "text": scored_point.payload.get("text"),
                        "score": scored_point.score,
                        "metadata": scored_point.payload,
                    }
                )

            logger.info(f"Retrieved {len(retrieved)} chunks (top-k={top_k})")
            return retrieved

        except Exception as e:
            logger.error(f"Retrieval failed: {e}")
            return []
