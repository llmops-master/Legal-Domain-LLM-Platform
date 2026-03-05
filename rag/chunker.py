"""Document chunking module for RAG.

Handles splitting documents into semantically meaningful chunks 
while preserving document and metadata information.
"""

import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class DocumentChunker:
    """Splits documents into chunks for embedding and retrieval."""

    def __init__(self, chunk_size: int = 512, overlap: int = 50):
        """
        Args:
            chunk_size: Target chunk size in tokens (approx).
            overlap: Number of tokens to overlap between chunks.
        """
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk_text(
        self,
        text: str,
        document_id: str,
        metadata: Optional[Dict] = None,
    ) -> List[Dict]:
        """Chunk text into overlapping segments with metadata.

        Args:
            text: Full document text.
            document_id: Unique document identifier.
            metadata: Document-level metadata (jurisdiction, practice_area, etc.).

        Returns:
            List of chunk dicts: {text, chunk_id, document_id, metadata, ...}
        """
        if not text or not document_id:
            logger.warning("Empty text or document_id; returning empty chunks")
            return []

        metadata = metadata or {}

        # Simple token-based splitting (approximate; real impl uses tokenizer)
        words = text.split()
        chunks = []

        i = 0
        chunk_num = 0
        while i < len(words):
            # Extract chunk
            chunk_words = words[i : i + self.chunk_size]
            chunk_text = " ".join(chunk_words)

            if not chunk_text.strip():
                i += self.chunk_size
                continue

            chunk_dict = {
                "chunk_id": f"{document_id}__chunk_{chunk_num}",
                "document_id": document_id,
                "text": chunk_text,
                "chunk_num": chunk_num,
                "start_word": i,
                "end_word": min(i + self.chunk_size, len(words)),
                **metadata,  # Include document-level metadata
            }
            chunks.append(chunk_dict)

            # Advance with overlap
            i += self.chunk_size - self.overlap
            chunk_num += 1

        logger.info(
            f"Chunked document {document_id} into {len(chunks)} chunks "
            f"(size={self.chunk_size}, overlap={self.overlap})"
        )
        return chunks
