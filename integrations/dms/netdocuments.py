"""
NetDocuments DMS connector.
Handle API key authentication and file retrieval.
"""

from typing import List, Dict, Any
import requests


class NetDocumentsConnector:
    def __init__(self, api_key: str, base_url: str = "https://api.netdocuments.com"):
        self.api_key = api_key
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'X-API-KEY': self.api_key,
            'Content-Type': 'application/json'
        })

    def authenticate(self) -> None:
        """Validate API key by making a test request."""
        # NetDocuments uses API key in headers, no separate auth call needed
        # Test with a simple endpoint
        test_url = f"{self.base_url}/v1/Auth/Test"
        response = self.session.get(test_url)
        response.raise_for_status()

    def list_documents(self, cabinet_id: str) -> List[Dict[str, Any]]:
        """Return basic metadata for documents in a cabinet."""
        url = f"{self.base_url}/v1/Cabinets/{cabinet_id}/Documents"
        response = self.session.get(url)
        response.raise_for_status()
        data = response.json()
        
        documents = []
        for doc in data.get('documents', []):
            documents.append({
                'id': doc['id'],
                'name': doc['name'],
                'type': doc.get('document_type', 'unknown'),
                'size': doc.get('size', 0),
                'created_date': doc.get('created_date'),
                'modified_date': doc.get('modified_date')
            })
        return documents

    def download_document(self, doc_id: str) -> bytes:
        """Fetch the raw bytes of a document."""
        url = f"{self.base_url}/v1/Documents/{doc_id}/Download"
        response = self.session.get(url)
        response.raise_for_status()
        return response.content
