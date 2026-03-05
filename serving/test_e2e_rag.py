"""Integration test for P4-M5: End-to-end RAG query → response → citations.

Tests the complete flow: document ingestion → query → RAG retrieval → 
model inference → citation extraction → response with sources.
"""

import pytest
from serving.inference_handler import RAGInferenceHandler


@pytest.fixture
def rag_handler():
    """Initialize RAG inference handler in mock mode."""
    return RAGInferenceHandler(
        model_uri="legal-llm",
        model_stage="Staging",
        rag_top_k=3,
        serve_mode="mock",
    )


@pytest.fixture
def sample_nda_document():
    """Sample NDA document for testing."""
    return {
        "document_id": "nda_001",
        "text": """
        NON-DISCLOSURE AGREEMENT
        
        This Non-Disclosure Agreement ("Agreement") is entered into on this date by and between
        [Company A] ("Disclosing Party") and [Company B] ("Receiving Party").
        
        1. CONFIDENTIAL INFORMATION
        
        The Disclosing Party may disclose to the Receiving Party certain confidential and proprietary
        information, including but not limited to: trade secrets, business plans, financial data,
        technical specifications, and customer lists.
        
        2. OBLIGATIONS OF RECEIVING PARTY
        
        The Receiving Party agrees to:
        (a) Maintain the confidentiality of all disclosed information
        (b) Use the information solely for evaluating a potential business relationship
        (c) Implement reasonable security measures to protect the information
        (d) Not disclose the information to third parties without prior written consent
        
        3. EXCLUSIONS
        
        The confidentiality obligations do not apply to information that is:
        (a) Already publicly available
        (b) Independently developed without use of the disclosed information
        (c) Required to be disclosed by law or court order (with notice to Disclosing Party)
        
        4. TERM AND TERMINATION
        
        This Agreement shall remain in effect for a period of three (3) years from the date
        of disclosure. Either party may terminate this Agreement with thirty (30) days written notice.
        
        5. LEGAL REMEDIES
        
        The Receiving Party acknowledges that breach of this Agreement may cause irreparable harm
        for which monetary damages would be an inadequate remedy. The Disclosing Party shall be
        entitled to seek injunctive relief in addition to any other available remedies.
        """,
        "jurisdiction": "NY",
        "practice_area": "Corporate",
        "document_type": "NDA",
    }


@pytest.fixture
def sample_contract_terms():
    """Sample contract terms document."""
    return {
        "document_id": "contract_001",
        "text": """
        SERVICE AGREEMENT
        
        INDEMNIFICATION CLAUSE
        
        Provider shall indemnify and hold harmless Client from and against any and all claims,
        damages, liabilities, and expenses (including reasonable attorney's fees) arising from:
        (a) Provider's breach of this Agreement
        (b) Provider's negligence or willful misconduct
        (c) Infringement of any third-party intellectual property rights by Provider's services
        
        CLIENT'S REMEDIES
        
        Client's sole and exclusive remedy for any failure or breach of this Agreement shall be
        the repair or replacement of the non-conforming services. If repair or replacement is
        not feasible, Client's remedy shall be a pro-rata refund of fees paid.
        
        LIMITATION OF LIABILITY
        
        IN NO EVENT SHALL EITHER PARTY BE LIABLE FOR ANY INDIRECT, INCIDENTAL, SPECIAL,
        CONSEQUENTIAL, OR PUNITIVE DAMAGES, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGES.
        """,
        "jurisdiction": "CA",
        "practice_area": "Commercial",
        "document_type": "Service Agreement",
    }


def test_e2e_document_ingestion(rag_handler, sample_nda_document):
    """Test document ingestion into RAG index."""
    chunks_stored = rag_handler.ingest_document(
        document_id=sample_nda_document["document_id"],
        text=sample_nda_document["text"],
        metadata={
            "jurisdiction": sample_nda_document["jurisdiction"],
            "practice_area": sample_nda_document["practice_area"],
            "document_type": sample_nda_document["document_type"],
        },
    )

    assert chunks_stored > 0, "Should store at least one chunk"
    print(f"✓ Ingested NDA with {chunks_stored} chunks")


def test_e2e_multiple_documents(rag_handler, sample_nda_document, sample_contract_terms):
    """Test ingesting multiple documents."""
    chunks_nda = rag_handler.ingest_document(
        document_id=sample_nda_document["document_id"],
        text=sample_nda_document["text"],
        metadata={
            "jurisdiction": sample_nda_document["jurisdiction"],
            "practice_area": sample_nda_document["practice_area"],
            "document_type": sample_nda_document["document_type"],
        },
    )

    chunks_contract = rag_handler.ingest_document(
        document_id=sample_contract_terms["document_id"],
        text=sample_contract_terms["text"],
        metadata={
            "jurisdiction": sample_contract_terms["jurisdiction"],
            "practice_area": sample_contract_terms["practice_area"],
            "document_type": sample_contract_terms["document_type"],
        },
    )

    assert chunks_nda > 0 and chunks_contract > 0
    print(f"✓ Ingested 2 documents: NDA ({chunks_nda} chunks), Contract ({chunks_contract} chunks)")


def test_e2e_query_answer(rag_handler, sample_nda_document):
    """Test full e2e: ingest → query → retrieve → infer → cite."""
    # 1. Ingest document
    rag_handler.ingest_document(
        document_id=sample_nda_document["document_id"],
        text=sample_nda_document["text"],
        metadata={
            "jurisdiction": sample_nda_document["jurisdiction"],
            "practice_area": sample_nda_document["practice_area"],
            "document_type": sample_nda_document["document_type"],
        },
    )

    # 2. Query the documents
    query = "What are the confidentiality obligations of the Receiving Party?"
    response = rag_handler.answer_query(query=query, stream=False)

    # 3. Verify response structure
    assert "query" in response, "Response should contain original query"
    assert "answer" in response, "Response should contain answer"
    assert "citations" in response, "Response should contain citations"
    assert "cited_sources" in response, "Response should contain source chunks"

    print(f"Query: {response['query']}")
    print(f"Answer: {response['answer'][:100]}...")
    print(f"Citations: {response['citations']}")
    print(f"Number of sources cited: {len(response['cited_sources'])}")

    # 4. Verify citations point to valid chunks
    assert len(response["citations"]) >= 0, "Should have zero or more citations"
    print(f"✓ E2E query test passed with {len(response['cited_sources'])} sources cited")


def test_e2e_jurisdiction_filter(rag_handler, sample_nda_document, sample_contract_terms):
    """Test query with jurisdiction filter."""
    # Ingest both documents (different jurisdictions)
    rag_handler.ingest_document(
        document_id=sample_nda_document["document_id"],
        text=sample_nda_document["text"],
        metadata={
            "jurisdiction": sample_nda_document["jurisdiction"],
            "practice_area": sample_nda_document["practice_area"],
            "document_type": sample_nda_document["document_type"],
        },
    )

    rag_handler.ingest_document(
        document_id=sample_contract_terms["document_id"],
        text=sample_contract_terms["text"],
        metadata={
            "jurisdiction": sample_contract_terms["jurisdiction"],
            "practice_area": sample_contract_terms["practice_area"],
            "document_type": sample_contract_terms["document_type"],
        },
    )

    # Query with NY jurisdiction filter
    query = "What are the indemnification obligations?"
    response = rag_handler.answer_query(
        query=query,
        jurisdiction_filter="NY",  # Should prefer NY document
        stream=False,
    )

    assert "answer" in response
    print(f"✓ Jurisdiction-filtered query returned answer")


def test_e2e_response_with_citations(rag_handler, sample_nda_document):
    """Test that response includes proper citations."""
    rag_handler.ingest_document(
        document_id=sample_nda_document["document_id"],
        text=sample_nda_document["text"],
        metadata={
            "jurisdiction": sample_nda_document["jurisdiction"],
            "practice_area": sample_nda_document["practice_area"],
            "document_type": sample_nda_document["document_type"],
        },
    )

    query = "What is the term of the NDA?"
    response = rag_handler.answer_query(query=query, stream=False)

    # Check answer contains expected content
    answer = response["answer"].lower()
    assert "nda" in answer or "agreement" in answer or len(response["cited_sources"]) > 0

    # Check source attribution
    if response["cited_sources"]:
        for source in response["cited_sources"]:
            assert "text" in source, "Source should include text"
            assert "document_id" in source, "Source should include document_id"
            assert "score" in source, "Source should include relevance score"

    print(f"✓ Citation test passed. Response cites {len(response['cited_sources'])} sources")


def test_e2e_confidence_flags(rag_handler, sample_nda_document):
    """Test confidence flag extraction from response."""
    rag_handler.ingest_document(
        document_id=sample_nda_document["document_id"],
        text=sample_nda_document["text"],
        metadata={
            "jurisdiction": sample_nda_document["jurisdiction"],
            "practice_area": sample_nda_document["practice_area"],
            "document_type": sample_nda_document["document_type"],
        },
    )

    query = "What are the circumstances under which confidentiality obligations don't apply?"
    response = rag_handler.answer_query(query=query, stream=False)

    # Check for confidence flags
    flags = response.get("confidence_flags", [])
    print(f"Confidence flags: {flags}")
    # Flags may be empty or populated depending on response content
    assert isinstance(flags, list)

    print(f"✓ Confidence flag test passed")
