"""
Relativity e-discovery connector.
Handle authentication and document search/export.
"""

from typing import List, Dict, Any
import requests


class RelativityConnector:
    def __init__(self, username: str, password: str, base_url: str, client_id: str = None, client_secret: str = None):
        self.username = username
        self.password = password
        self.base_url = base_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.session = requests.Session()
        self.token = None

    def authenticate(self) -> None:
        """Authenticate against Relativity API."""
        token_url = f"{self.base_url}/Relativity/Identity/connect/token"
        data = {
            'grant_type': 'password',
            'username': self.username,
            'password': self.password,
            'scope': 'SystemUserInfo'
        }
        if self.client_id and self.client_secret:
            data.update({
                'client_id': self.client_id,
                'client_secret': self.client_secret
            })
        
        response = self.session.post(token_url, data=data)
        response.raise_for_status()
        token_data = response.json()
        self.token = token_data['access_token']
        self.session.headers.update({
            'Authorization': f'Bearer {self.token}',
            'Content-Type': 'application/json'
        })

    def search_custodians(self, workspace_id: int, query: str) -> List[Dict[str, Any]]:
        """Search documents within a workspace."""
        url = f"{self.base_url}/Relativity.REST/api/Relativity.Services.Search.ISearchModule/Document%20Search%20Manager/QueryAsync"
        payload = {
            "workspaceId": workspace_id,
            "searchCriteria": {
                "condition": f"'Full Text' CONTAINS '{query}'"
            },
            "fields": ["Control Number", "File Name", "Custodian", "Date Created"],
            "sort": []
        }
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        
        documents = []
        for doc in data.get('Results', []):
            fields = doc.get('Fields', [])
            documents.append({
                'control_number': next((f['Value'] for f in fields if f['Name'] == 'Control Number'), ''),
                'file_name': next((f['Value'] for f in fields if f['Name'] == 'File Name'), ''),
                'custodian': next((f['Value'] for f in fields if f['Name'] == 'Custodian'), ''),
                'date_created': next((f['Value'] for f in fields if f['Name'] == 'Date Created'), '')
            })
        return documents

    def export_documents(self, workspace_id: int, search_id: str) -> bytes:
        """Trigger an export and retrieve documents."""
        # This is simplified; actual export involves creating a production set and downloading
        url = f"{self.base_url}/Relativity.REST/api/Relativity.Services.Export.IExportModule/ExportAsync"
        payload = {
            "workspaceId": workspace_id,
            "searchId": search_id,
            "exportFormat": "Native"
        }
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        # In reality, this would return a job ID, then poll for completion and download
        # For simplicity, assume direct download
        return response.content
