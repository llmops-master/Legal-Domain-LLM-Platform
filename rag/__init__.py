"""RAG (Retrieval-Augmented Generation) module for legal document processing.

This module handles document chunking, embedding generation, vector DB storage,
and retrieval with metadata filtering for jurisdiction, practice area, clauses, etc.
"""

__all__ = ["chunker", "embeddings", "retriever"]
