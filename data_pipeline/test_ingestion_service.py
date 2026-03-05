"""Tests for DataIngestionService integration points"""
import pytest
from unittest.mock import patch, MagicMock

from data_pipeline.ingestion_service import DataIngestionService


class DummyConnector:
    def __init__(self, **kwargs):
        pass

    async def authenticate(self):
        return

    def list_documents(self, arg):
        return [{"id": "doc1"}, {"id": "doc2"}]


@patch("data_pipeline.ingestion_service.get_connector", return_value=DummyConnector())
@pytest.mark.asyncio
async def test_ingest_from_connector(mock_get_conn):
    service = DataIngestionService(storage_client=None, db_connection=None)
    result = await service.ingest_from_connector("imanage", project_id=1, workspace_id="ws123")
    assert result["total"] == 2
    assert result["failed"] == 2
