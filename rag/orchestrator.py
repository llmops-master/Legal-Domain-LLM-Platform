"""RAG orchestrator module for end-to-end document processing and retrieval."""

import logging
from typing import List, Dict, Optional

from rag.chunker import DocumentChunker
from rag.embeddings import EmbeddingGenerator
from rag.retriever import QdrantRetriever

logger = logging.getLogger(__name__)


class RAGOrchestrator:
    """Orchestrates chunking, embedding, storage, and retrieval for RAG."""

    def __init__(
        self,
        chunk_size: int = 512,
        embedding_model: str = "all-mpnet-base-v2",
        qdrant_url: str = "http://localhost:6333",
    ):
        self.chunker = DocumentChunker(chunk_size=chunk_size)
        self.embeddings = EmbeddingGenerator(model_name=embedding_model)
        self.retriever = QdrantRetriever(qdrant_url=qdrant_url)

    def ingest_document(
        self, document_id: str, text: str, metadata: Optional[Dict] = None
    ) -> int:
        """Ingest a document: chunk, embed, and store in Qdrant.

        Args:
            document_id: Unique document identifier.
            text: Full document text.
            metadata: Document-level metadata (jurisdiction, practice_area, etc.).

        Returns:
            Number of chunks stored successfully.
        """
        metadata = metadata or {}

        # 1. Chunk the document
        chunks = self.chunker.chunk_text(text, document_id, metadata)
        if not chunks:
            logger.warning(f"No chunks generated for document {document_id}")
            return 0

        logger.info(f"Generated {len(chunks)} chunks for document {document_id}")

        # 2. Embed all chunks
        chunk_texts = [chunk["text"] for chunk in chunks]
        embeddings = self.embeddings.embed_texts(chunk_texts)

        # 3. Store chunks in Qdrant
        stored_count = 0
        for i, chunk in enumerate(chunks):
            embedding = embeddings[i]
            success = self.retriever.store_chunk(
                chunk_id=chunk["chunk_id"],
                embedding=embedding,
                metadata=chunk,
            )
            if success:
                stored_count += 1

        logger.info(f"Stored {stored_count}/{len(chunks)} chunks for document {document_id}")
        return stored_count

    def retrieve_for_query(
        self, query: str, top_k: int = 5, filters: Optional[Dict] = None
    ) -> List[Dict]:
        """Retrieve relevant chunks for a user query.

        Args:
            query: User query text.
            top_k: Number of chunks to retrieve.
            filters: Optional metadata filters.

        Returns:
            List of relevant chunks with metadata and scores.
        """
        # 1. Embed the query
        query_embedding = self.embeddings.embed_query(query)

        # 2. Retrieve from Qdrant
        results = self.retriever.retrieve(
            query_embedding=query_embedding, top_k=top_k, filters=filters
        )

        return results

    def construct_rag_prompt(
        self, system_prompt: str, query: str, retrieved_chunks: List[Dict]
    ) -> str:
        """Construct a prompt with RAG context.

        Args:
            system_prompt: System instructions for the model.
            query: User query.
            retrieved_chunks: Retrieved relevant chunks.

        Returns:
            Formatted prompt string ready for inference.
        """
        context = "\n\n".join(
            [f"[Chunk {i+1}]\n{chunk.get('text', '')}" for i, chunk in enumerate(retrieved_chunks)]
        )

        prompt = f"""{system_prompt}

PROVIDED CONTEXT:
{context}

USER QUERY:
{query}

ANSWER (cite sources):
"""
        return prompt
