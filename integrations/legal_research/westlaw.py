"""
Westlaw legal research API connector.
Handle authentication and document search/retrieval.
"""

from typing import List, Dict, Any
import requests


class WestlawConnector:
    def __init__(self, api_key: str, base_url: str = "https://api.westlaw.com"):
        self.api_key = api_key
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        })

    def authenticate(self) -> None:
        """Validate API key."""
        # Westlaw might require token refresh, but for simplicity, assume API key is sufficient
        pass

    def search(self, query: str) -> List[Dict[str, Any]]:
        """Perform a research query and return citations/results."""
        url = f"{self.base_url}/research/v1/search"
        payload = {
            "query": query,
            "jurisdiction": "US",
            "maxResults": 10
        }
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        
        results = []
        for item in data.get('results', []):
            results.append({
                'citation': item.get('citation'),
                'title': item.get('title'),
                'summary': item.get('summary'),
                'url': item.get('url')
            })
        return results

    def fetch_document(self, citation: str) -> str:
        """Retrieve text for a given citation."""
        url = f"{self.base_url}/research/v1/document"
        payload = {"citation": citation}
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        return data.get('text', '')
