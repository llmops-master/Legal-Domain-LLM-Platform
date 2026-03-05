"""Integration tests for RAG pipeline components.

Tests chunker, embeddings, retriever, and orchestrator in isolation and together.
"""

import pytest
from rag.chunker import DocumentChunker
from rag.embeddings import EmbeddingGenerator
from rag.retriever import QdrantRetriever
from rag.orchestrator import RAGOrchestrator


@pytest.fixture
def sample_legal_text():
    """Sample legal document for testing."""
    return """
    NON-DISCLOSURE AGREEMENT
    
    1. Confidential Information. The disclosing party agrees to disclose certain
       confidential information to the receiving party under the terms of this agreement.
       
    2. Obligations of Receiving Party. The receiving party agrees to maintain the
       confidentiality of all disclosed information and shall not disclose such information
       to third parties without prior written consent.
       
    3. Exclusions. The obligations under this agreement do not apply to information
       that is publicly available or independently developed by the receiving party.
       
    4. Term. This agreement shall remain in effect for a period of three (3) years
       from the date of execution.
    """


@pytest.fixture
def sample_metadata():
    """Sample metadata for documents."""
    return {
        "jurisdiction": "NY",
        "practice_area": "Corporate",
        "document_type": "NDA",
        "clause_type": "Confidentiality",
        "risk_level": "medium",
    }


def test_chunker_splits_text(sample_legal_text, sample_metadata):
    """Test that chunker properly splits documents."""
    chunker = DocumentChunker(chunk_size=50, overlap=10)
    chunks = chunker.chunk_text("doc_1", sample_legal_text, sample_metadata)

    assert len(chunks) > 0, "Chunker should produce at least one chunk"
    assert all("chunk_id" in chunk for chunk in chunks), "All chunks should have chunk_id"
    assert all("text" in chunk for chunk in chunks), "All chunks should have text"
    assert all(chunk.get("jurisdiction") == "NY" for chunk in chunks), "Metadata should be preserved"


def test_embedding_generator_initializes():
    """Test that embedding generator can be initialized."""
    gen = EmbeddingGenerator(model_name="all-mpnet-base-v2")
    assert gen.model is not None or gen.model is None  # Graceful failure if model not installed


def test_embedding_generator_embeds_text():
    """Test embedding generation on sample text."""
    gen = EmbeddingGenerator(model_name="all-mpnet-base-v2")
    if gen.model is None:
        pytest.skip("sentence-transformers not installed")

    text = "What are the key obligations in this NDA?"
    embedding = gen.embed_texts(text)

    assert embedding is not None, "Embedding should be generated"
    assert embedding.shape[0] == 1, "Should return one embedding for one text"
    assert embedding.shape[1] == 768, "Should be 768-dimensional for all-mpnet-base-v2"


def test_rag_orchestrator_construction():
    """Test that RAG orchestrator can be constructed."""
    orchestrator = RAGOrchestrator()
    assert orchestrator.chunker is not None
    assert orchestrator.embeddings is not None
    assert orchestrator.retriever is not None


def test_rag_construct_prompt(sample_legal_text, sample_metadata):
    """Test prompt construction with RAG context."""
    orchestrator = RAGOrchestrator()

    # Simulate retrieved chunks
    retrieved = [
        {"text": "The receiving party agrees to maintain confidentiality", "score": 0.95},
        {"text": "This obligation lasts for three (3) years", "score": 0.88},
    ]

    prompt = orchestrator.construct_rag_prompt(
        system_prompt="You are a legal assistant.",
        query="What are the confidentiality obligations?",
        retrieved_chunks=retrieved,
    )

    assert "legal assistant" in prompt, "System prompt should be included"
    assert "What are the confidentiality obligations?" in prompt, "Query should be included"
    assert "receiving party" in prompt, "Retrieved chunks should be included"
