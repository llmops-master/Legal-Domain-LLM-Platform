"""Inference handler integrating RAG, prompt orchestration, and model serving."""

import logging
from typing import Dict, List, Optional, AsyncGenerator

from rag.orchestrator import RAGOrchestrator
from rag.prompt_orchestrator import LegalPromptOrchestrator
from serving.model_loader import ServingModelLoader
from serving.vllm_adapter import VLLMAdapter

logger = logging.getLogger(__name__)


class RAGInferenceHandler:
    """Handles end-to-end inference with RAG integration."""

    def __init__(
        self,
        model_uri: str = "legal-llm",
        model_stage: str = "Staging",
        rag_top_k: int = 5,
        serve_mode: str = "mock",
    ):
        """
        Args:
            model_uri: Model name or URI from MLflow registry.
            model_stage: Model stage (Staging, Production, etc.).
            rag_top_k: Number of relevant chunks to retrieve.
            serve_mode: Serving mode (mock, vllm, triton).
        """
        self.model_uri = model_uri
        self.model_stage = model_stage
        self.rag_top_k = rag_top_k
        self.serve_mode = serve_mode

        # Initialize components
        self.model_loader = ServingModelLoader()
        self.rag_orchestrator = RAGOrchestrator()
        self.prompt_orchestrator = LegalPromptOrchestrator()

        # Optional: Initialize vLLM adapter if serve_mode is vllm
        self.vllm_adapter = None
        if serve_mode == "vllm":
            self.vllm_adapter = VLLMAdapter()

        logger.info(
            f"Initialized RAGInferenceHandler: model={model_uri}, "
            f"stage={model_stage}, mode={serve_mode}"
        )

    def ingest_document(
        self, document_id: str, text: str, metadata: Optional[Dict] = None
    ) -> int:
        """Ingest a document into the RAG index.

        Args:
            document_id: Unique document identifier.
            text: Document text.
            metadata: Document metadata (jurisdiction, practice_area, etc.).

        Returns:
            Number of chunks stored.
        """
        return self.rag_orchestrator.ingest_document(document_id, text, metadata)

    def answer_query(
        self,
        query: str,
        jurisdiction_filter: Optional[str] = None,
        stream: bool = False,
    ) -> Dict:
        """Answer a query using RAG + model inference.

        Args:
            query: User query.
            jurisdiction_filter: Optional jurisdiction filter for retrieval.
            stream: If True, stream the response token-by-token.

        Returns:
            Response dict with answer, citations, and sources.
        """
        # 1. Retrieve relevant chunks from RAG
        filters = {}
        if jurisdiction_filter:
            filters["jurisdiction"] = jurisdiction_filter

        retrieved_chunks = self.rag_orchestrator.retrieve_for_query(
            query=query, top_k=self.rag_top_k, filters=filters
        )

        if not retrieved_chunks:
            logger.warning(f"No chunks retrieved for query: {query}")
            return {
                "query": query,
                "answer": "No relevant documents found in the knowledge base.",
                "citations": [],
                "cited_sources": [],
                "confidence_flags": ["no_context"],
            }

        # 2. Build prompt with RAG context
        prompt = self.prompt_orchestrator.build_rag_prompt(
            query=query, retrieved_chunks=retrieved_chunks, include_metadata=True
        )

        logger.info(f"Built RAG prompt with {len(retrieved_chunks)} chunks")

        # 3. Run inference
        if self.serve_mode == "mock":
            model_response = self._mock_inference(prompt)
        elif self.serve_mode == "vllm":
            if not self.vllm_adapter or not self.vllm_adapter.available:
                model_response = "[ERROR] vLLM not available"
            else:
                model_response = self.vllm_adapter.predict_sync(prompt)
        else:
            model_response = f"[ERROR] Unknown serve mode: {self.serve_mode}"

        # 4. Extract citations and build response
        response_obj = self.prompt_orchestrator.build_response_with_sources(
            query=query,
            model_response=model_response,
            retrieved_chunks=retrieved_chunks,
        )

        return response_obj

    def answer_query_stream(
        self,
        query: str,
        jurisdiction_filter: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """Stream answer tokens for a query.

        Args:
            query: User query.
            jurisdiction_filter: Optional jurisdiction filter.

        Yields:
            Response tokens as they are generated.
        """

        async def _stream_gen():
            # Retrieve chunks
            filters = {}
            if jurisdiction_filter:
                filters["jurisdiction"] = jurisdiction_filter

            retrieved_chunks = self.rag_orchestrator.retrieve_for_query(
                query=query, top_k=self.rag_top_k, filters=filters
            )

            # Build prompt
            prompt = self.prompt_orchestrator.build_rag_prompt(
                query=query, retrieved_chunks=retrieved_chunks
            )

            # Stream from model
            if self.serve_mode == "vllm" and self.vllm_adapter and self.vllm_adapter.available:
                async for chunk in self.vllm_adapter.predict_stream(prompt):
                    yield chunk
            else:
                # Mock streaming
                for word in prompt.split():
                    yield f"{word} ".encode("utf-8")

        return _stream_gen()

    def _mock_inference(self, prompt: str) -> str:
        """Mock inference for testing (returns prompt summary).

        Args:
            prompt: Full prompt.

        Returns:
            Mock response text.
        """
        # Simple mock: echo back the query portion of the prompt
        if "USER QUERY:" in prompt:
            query_part = prompt.split("USER QUERY:")[-1].strip()
            return f"[Mock Answer] Based on the provided documents, {query_part[:50]}..."
        return "[Mock Answer] Unable to process query."
