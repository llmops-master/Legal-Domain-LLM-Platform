# Integration Adapters (Phase 6)

This document outlines the architecture and planned connectors for external legal systems.

## Objectives

- Allow the platform to ingest documents and metadata directly from clients' Document Management Systems (DMS).
- Support e-discovery exports from common tools such as Relativity.
- Optionally enrich queries with legal research results via Westlaw, LexisNexis, or similar.
- Secure all connections using OAuth2 or SAML where available.

## Connectors

### DMS Platforms
- **iManage** – REST API with OAuth2/SAML authentication, workspace/cabinet browsing, document download.
- **NetDocuments** – API key / OAuth2 support for retrieving cabinets and files.

### E-Discovery
- **Relativity** – session-based authentication, search harvests, export packages.

### Legal Research (Optional)
- **Westlaw / LexisNexis** – query APIs returning citations, statutes, case law; used to augment RAG responses.

## Architecture

Each connector will live under `integrations/` and provide a uniform interface:

```python
class BaseConnector:
    def authenticate(self) -> None: ...
    def list_items(self, *args, **kwargs) -> List[Dict]: ...
    def fetch_content(self, identifier: str) -> bytes | str: ...
```

Adapters will be registered in a factory so that the ingestion service can spin up tasks for a given source type.

```python
CONNECTOR_REGISTRY = {
    "imanage": IManageConnector,
    "netdocuments": NetDocumentsConnector,
    "relativity": RelativityConnector,
    "westlaw": WestlawConnector,
}
```

Workflows:
1. Admin adds a new external account via the UI, providing credentials and selecting the connector type.
2. Backend stores connection metadata securely.
3. Ingestion service calls `authenticate()` and then `list_documents()` or equivalent to queue files for ingestion.

## Security

- Connectors must not store raw credentials; use encrypted vault or environment variables.
- OAuth tokens should be refreshed automatically.
- All API calls logged for audit.

## Milestones

- **P6-M1:** Basic DMS connectors implemented and testable using mock responses.
- **P6-M2:** E-discovery connector operational with real Relativity sandbox or recorded interactions.
- **P6-M3:** Optional research API integrated and exercised in RAG pipeline.

## Testing

- Unit tests for each connector with HTTP mocking (`responses`, `httpretty`).
- Integration tests requiring credentials stored in secure test runner environment variables.

## Notes

This phase assumes clients have valid licenses for external services; it's the customer's responsibility to procure and maintain them. Implementation should be modular to allow adding additional connectors later (e.g. OpenText, iManage Cloud).

---
- Expand to other services as customer requirements dictate- Add configuration for each connector in `config/settings.py` and support via environment variables- Write unit/integration tests with vendor sandbox environments- Implement actual API calls and error handling## Next Steps``` docs = connector.list_documents(workspace_id="abc123")connector.authenticate()connector = IManageConnector(client_id="...", client_secret="...", base_url="https://imanage.example.com")from integrations.dms.imanager import IManageConnector```python## Usage Example- Tokens are stored securely (e.g., encrypted in the database or using a secrets vault).- OAuth2 flows may require client credentials, PKCE, or SAML assertions based on vendor requirements.- Connectors implement `authenticate()` to obtain tokens or session cookies.## AuthenticationEach connector exposes a common interface for authentication, listing, and fetching documents or results.```     westlaw.py        # optional research API  legal_research/    relativity.py     # stub for Relativity API  ediscovery/    netdocuments.py   # stub connector for NetDocuments    imanager.py       # stub connector for iManage  dms/integrations/```The `integrations/` package contains subpackages per system type:## Directory Structure- Support modern authentication schemes (OAuth2, SAML) with tenant-based credentials- Optionally integrate legal research APIs (Westlaw, LexisNexis) for enrichment- Enable ingestion from e-discovery systems (Relativity)- Provide pluggable connectors for popular DMS platforms (iManage, NetDocuments)## ObjectivesThis document describes Phase 6 work: connecting the platform with external legal systems such as document management, e-discovery, and research APIs.
This document outlines the architecture and planned connectors for external legal systems.

## Objectives

- Allow the platform to ingest documents and metadata directly from clients' Document Management Systems (DMS).
- Support e-discovery exports from common tools such as Relativity.
- Optionally enrich queries with legal research results via Westlaw, LexisNexis, or similar.
- Secure all connections using OAuth2 or SAML where available.

## Connectors

### DMS Platforms
- **iManage** – REST API with OAuth2/SAML authentication, workspace/cabinet browsing, document download.
- **NetDocuments** – API key / OAuth2 support for retrieving cabinets and files.

### E-Discovery
- **Relativity** – session-based authentication, search harvests, export packages.

### Legal Research (Optional)
- **Westlaw / LexisNexis** – query APIs returning citations, statutes, case law; used to augment RAG responses.

## Architecture

Each connector will live under `integrations/` and provide a uniform interface:

```python
class BaseConnector:
    def authenticate(self) -> None: ...
    def list_items(self, *args, **kwargs) -> List[Dict]: ...
    def fetch_content(self, identifier: str) -> bytes | str: ...
```

Adapters will be registered in a factory so that the ingestion service can spin up tasks for a given source type.

```python
CONNECTOR_REGISTRY = {
    "imanage": IManageConnector,
    "netdocuments": NetDocumentsConnector,
    "relativity": RelativityConnector,
    "westlaw": WestlawConnector,
}
```

Workflows:
1. Admin adds a new external account via the UI, providing credentials and selecting the connector type.
2. Backend stores connection metadata securely.
3. Ingestion service calls `authenticate()` and then `list_documents()` or equivalent to queue files for ingestion.

## Security

- Connectors must not store raw credentials; use encrypted vault or environment variables.
- OAuth tokens should be refreshed automatically.
- All API calls logged for audit.

## Milestones

- **P6-M1:** Basic DMS connectors implemented and testable using mock responses.
- **P6-M2:** E-discovery connector operational with real Relativity sandbox or recorded interactions.
- **P6-M3:** Optional research API integrated and exercised in RAG pipeline.

## Testing

- Unit tests for each connector with HTTP mocking (`responses`, `httpretty`).
- Integration tests requiring credentials stored in secure test runner environment variables.

## Notes

This phase assumes clients have valid licenses for external services; it's the customer's responsibility to procure and maintain them.  Implementation should be modular to allow adding additional connectors later (e.g. OpenText, iManage Cloud).  

---
