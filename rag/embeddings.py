"""Embedding generation module for RAG.

Uses sentence-transformers to embed text chunks for vector DB storage.
"""

import logging
from typing import List, Union, Optional
import numpy as np

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """Generate embeddings for text chunks using sentence-transformers."""

    def __init__(self, model_name: str = "all-mpnet-base-v2"):
        """
        Args:
            model_name: Sentence-transformers model name. Default is a strong
                       legal-domain model (multi-lingual, 768-dim embeddings).
        """
        self.model_name = model_name
        self.model = None
        self.embedding_dim = None
        self._init_model()

    def _init_model(self):
        """Load the sentence-transformers model (lazy init)."""
        try:
            from sentence_transformers import SentenceTransformer

            logger.info(f"Loading embedding model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            # Get embedding dimension
            test_emb = self.model.encode("test")
            self.embedding_dim = len(test_emb)
            logger.info(f"Embedding dimension: {self.embedding_dim}")
        except ImportError:
            logger.warning(
                "sentence-transformers not installed; embeddings will be unavailable"
            )
            self.model = None

    def embed_texts(
        self, texts: Union[str, List[str]], batch_size: int = 32
    ) -> np.ndarray:
        """Embed one or more texts.

        Args:
            texts: Single text or list of texts.
            batch_size: Batch size for encoding (larger = faster but more memory).

        Returns:
            Numpy array of embeddings (shape: N x embedding_dim).
        """
        if not self.model:
            raise RuntimeError(
                "Embedding model not loaded. Check sentence-transformers installation."
            )

        if isinstance(texts, str):
            texts = [texts]

        logger.info(f"Embedding {len(texts)} text(s) with batch_size={batch_size}")
        embeddings = self.model.encode(texts, batch_size=batch_size, show_progress_bar=False)
        return embeddings

    def embed_query(self, query: str) -> np.ndarray:
        """Embed a query using the same model."""
        return self.embed_texts(query)
