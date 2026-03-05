"""Prompt orchestration module for integrating RAG with model inference.

Constructs prompts with RAG context, handles source attribution, and prepares
responses with citations for display in the UI.
"""

import logging
from typing import List, Dict, Optional, Tuple

logger = logging.getLogger(__name__)


class LegalPromptOrchestrator:
    """Orchestrates prompt construction for legal domain queries with RAG context."""

    def __init__(
        self,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ):
        """
        Args:
            system_prompt: System instructions for the model. If None, uses default legal assistant prompt.
            temperature: Sampling temperature (0.0-1.0).
            max_tokens: Maximum tokens in the response.
        """
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.system_prompt = system_prompt or self._default_legal_prompt()

    def _default_legal_prompt(self) -> str:
        """Default system prompt for legal assistant."""
        return """You are a legal assistant AI trained on legal documents and statutes.

Your responsibilities:
1. Answer questions based on provided document context.
2. Always cite your sources by referencing [Chunk N] where information comes from.
3. Flag any assumptions or areas of uncertainty.
4. Do not generate legal advice beyond what is explicitly stated in the documents.
5. Highlight any conflicting or ambiguous information.

Guidelines:
- Be precise and cite specific clauses or sections.
- If information is not found in the provided context, state so explicitly.
- Recommend human legal review for critical decisions.
"""

    def build_rag_prompt(
        self,
        query: str,
        retrieved_chunks: List[Dict],
        include_metadata: bool = True,
    ) -> str:
        """Build a prompt with RAG context.

        Args:
            query: User query/question.
            retrieved_chunks: List of retrieved chunks with metadata.
            include_metadata: Whether to include document metadata (jurisdiction, practice area, etc.).

        Returns:
            Formatted prompt ready for model inference.
        """
        # Format retrieved chunks with source attribution
        context_parts = []
        for i, chunk in enumerate(retrieved_chunks, 1):
            chunk_text = chunk.get("text", "")
            chunk_id = chunk.get("chunk_id", f"chunk_{i}")
            score = chunk.get("score", 0.0)

            # Include metadata if requested
            metadata_info = ""
            if include_metadata:
                jurisdiction = chunk.get("jurisdiction", "Unknown")
                practice_area = chunk.get("practice_area", "General")
                doc_type = chunk.get("document_type", "Document")
                metadata_info = f" [{jurisdiction}, {practice_area}, {doc_type}]"

            context_parts.append(
                f"[Chunk {i}] (relevance: {score:.2f}){metadata_info}\n{chunk_text}"
            )

        context = "\n\n---\n\n".join(context_parts)

        # Construct final prompt
        prompt = f"""{self.system_prompt}

RELEVANT CONTEXT FROM DOCUMENTS:
{context}

USER QUERY:
{query}

ANSWER (cite [Chunk N] for sources):
"""
        return prompt

    def extract_citations(self, response_text: str) -> Tuple[str, List[int]]:
        """Extract citation references from model response.

        Args:
            response_text: Model-generated response text.

        Returns:
            Tuple of (cleaned_text, list_of_cited_chunk_ids).
        """
        import re

        # Find all [Chunk N] references
        citations = re.findall(r"\[Chunk (\d+)\]", response_text)
        chunk_ids = [int(c) for c in citations]

        logger.info(f"Extracted {len(chunk_ids)} citations from response")
        return response_text, chunk_ids

    def build_response_with_sources(
        self,
        query: str,
        model_response: str,
        retrieved_chunks: List[Dict],
    ) -> Dict:
        """Build a complete response object with sources and citations.

        Args:
            query: Original user query.
            model_response: Model-generated response text.
            retrieved_chunks: Retrieved chunks used for RAG context.

        Returns:
            Response dict with text, citations, and source chunks.
        """
        response_text, cited_chunk_ids = self.extract_citations(model_response)

        # Map cited chunk IDs to full chunk data
        cited_chunks = []
        for chunk_id in cited_chunk_ids:
            if 0 < chunk_id <= len(retrieved_chunks):
                cited_chunks.append(retrieved_chunks[chunk_id - 1])

        response_obj = {
            "query": query,
            "answer": response_text,
            "citations": cited_chunk_ids,
            "cited_sources": [
                {
                    "chunk_id": chunk.get("chunk_id"),
                    "document_id": chunk.get("document_id"),
                    "text": chunk.get("text"),
                    "jurisdiction": chunk.get("jurisdiction"),
                    "practice_area": chunk.get("practice_area"),
                    "document_type": chunk.get("document_type"),
                    "score": chunk.get("score"),
                }
                for chunk in cited_chunks
            ],
            "confidence_flags": self._extract_confidence_flags(response_text),
        }

        return response_obj

    def _extract_confidence_flags(self, response_text: str) -> List[str]:
        """Extract confidence-related keywords from response.

        Args:
            response_text: Model response text.

        Returns:
            List of confidence flags (e.g., "uncertain", "assumption", "unclear").
        """
        flags = []
        uncertainty_keywords = [
            "uncertain",
            "unclear",
            "ambiguous",
            "assumption",
            "may",
            "might",
            "could",
            "not found",
            "cannot confirm",
        ]

        text_lower = response_text.lower()
        for keyword in uncertainty_keywords:
            if keyword in text_lower:
                flags.append(keyword)

        return list(set(flags))  # Deduplicate
