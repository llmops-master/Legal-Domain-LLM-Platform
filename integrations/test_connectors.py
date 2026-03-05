"""Unit tests for integration adapters with mock services."""

import pytest
from unittest.mock import Mock, patch

from integrations.dms.imanage import IManageConnector
from integrations.dms.netdocuments import NetDocumentsConnector
from integrations.ediscovery.relativity import RelativityConnector
from integrations.legal_research.westlaw import WestlawConnector
from integrations.legal_research.lexisnexis import LexisNexisConnector


@patch('integrations.dms.imanage.OAuth2Session')
def test_imanage_authenticate(mock_session):
    mock_session_instance = Mock()
    mock_session.return_value = mock_session_instance
    mock_session_instance.fetch_token.return_value = None
    
    conn = IManageConnector("id", "secret", "https://api.imanage.com")
    conn.authenticate()
    
    mock_session.assert_called_once()
    mock_session_instance.fetch_token.assert_called_once()


@patch('integrations.dms.netdocuments.requests.Session')
def test_netdocuments_authenticate(mock_session):
    mock_session_instance = Mock()
    mock_session.return_value = mock_session_instance
    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_session_instance.get.return_value = mock_response
    
    conn = NetDocumentsConnector("key", "https://api.netdocuments.com")
    conn.authenticate()
    
    mock_session_instance.get.assert_called_once()


@patch('integrations.ediscovery.relativity.requests.Session')
def test_relativity_authenticate(mock_session):
    mock_session_instance = Mock()
    mock_session.return_value = mock_session_instance
    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {'access_token': 'token'}
    mock_session_instance.post.return_value = mock_response
    
    conn = RelativityConnector("user", "pass", "https://relativity.com")
    conn.authenticate()
    
    mock_session_instance.post.assert_called_once()
    assert conn.token == 'token'


@patch('integrations.legal_research.westlaw.requests.Session')
def test_westlaw_search(mock_session):
    mock_session_instance = Mock()
    mock_session.return_value = mock_session_instance
    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {'results': [{'citation': '123', 'title': 'Test'}]}
    mock_session_instance.post.return_value = mock_response
    
    conn = WestlawConnector("key")
    results = conn.search("test query")
    
    assert len(results) == 1
    assert results[0]['citation'] == '123'


@patch('integrations.legal_research.lexisnexis.requests.Session')
def test_lexisnexis_search(mock_session):
    mock_session_instance = Mock()
    mock_session.return_value = mock_session_instance
    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {'results': [{'citation': '456', 'title': 'Test2'}]}
    mock_session_instance.post.return_value = mock_response
    
    conn = LexisNexisConnector("key")
    results = conn.search("test query")
    
    assert len(results) == 1
    assert results[0]['citation'] == '456'
