"""
iManage DMS connector.
Handle OAuth2 authentication and file retrieval.
"""

from typing import List, Dict, Any
import requests
from requests_oauthlib import OAuth2Session
from oauthlib.oauth2 import BackendApplicationClient


class IManageConnector:
    def __init__(self, client_id: str, client_secret: str, base_url: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.base_url = base_url
        self.token_url = f"{base_url}/auth/oauth2/token"
        self.api_base = f"{base_url}/api/v2"
        self.session = None

    def authenticate(self) -> None:
        """Perform OAuth2 client credentials handshake with iManage."""
        client = BackendApplicationClient(client_id=self.client_id)
        self.session = OAuth2Session(client=client)
        self.session.fetch_token(
            token_url=self.token_url,
            client_id=self.client_id,
            client_secret=self.client_secret
        )

    def list_documents(self, workspace_id: str) -> List[Dict[str, Any]]:
        """Return basic metadata for documents in a workspace."""
        if not self.session:
            raise RuntimeError("Not authenticated. Call authenticate() first.")
        
        url = f"{self.api_base}/workspaces/{workspace_id}/documents"
        response = self.session.get(url)
        response.raise_for_status()
        data = response.json()
        
        documents = []
        for doc in data.get('data', []):
            documents.append({
                'id': doc['id'],
                'name': doc['name'],
                'type': doc.get('document_type', 'unknown'),
                'size': doc.get('size', 0),
                'created_date': doc.get('created_date'),
                'modified_date': doc.get('modified_date')
            })
        return documents

    def download_document(self, document_id: str) -> bytes:
        """Fetch the raw bytes of a document."""
        if not self.session:
            raise RuntimeError("Not authenticated. Call authenticate() first.")
        
        url = f"{self.api_base}/documents/{document_id}/download"
        response = self.session.get(url)
        response.raise_for_status()
        return response.content
