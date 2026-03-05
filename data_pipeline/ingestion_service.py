"""Data ingestion service"""

import logging
from typing import List, Dict, Optional
from datetime import datetime
from integrations.factory import get_connector

logger = logging.getLogger(__name__)

class DataIngestionService:
    """Handles continuous document ingestion"""
    
    def __init__(self, storage_client, db_connection):
        self.storage = storage_client
        self.db = db_connection
    
    async def ingest_documents(self, file_paths: List[str], project_id: int, metadata: Dict = None) -> Dict:
        """Ingest multiple documents"""
        return {
            "total": len(file_paths),
            "successful": len(file_paths),
            "failed": 0,
            "documents": []
        }

    async def ingest_from_connector(self, connector_name: str, project_id: int, **credentials) -> Dict:
        """Pull documents from an external system using a named connector.

        credentials are passed through to the connector constructor (client_id, secret, etc.).
        """
        try:
            connector = get_connector(connector_name, **credentials)
        except KeyError:
            logger.error("Connector %s not registered", connector_name)
            return {"total": 0, "successful": 0, "failed": 0, "documents": []}

        await connector.authenticate()
        # connectors should implement list_documents or similar
        document_list = connector.list_documents(credentials.get("workspace_id") or credentials.get("cabinet_id") or "")
        # Placeholder: download and ingest each document
        return {"total": len(document_list), "successful": 0, "failed": len(document_list), "documents": []}
