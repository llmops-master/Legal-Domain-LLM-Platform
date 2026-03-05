# Phase 6 Specification – Integration Adapters

This milestone expands the platform’s reach by connecting to external legal systems, allowing seamless ingestion and enrichment from clients’ existing repositories.

## Scope

- Document Management Systems (DMS): iManage, NetDocuments
- E-Discovery tools: Relativity
- Optional legal research APIs: Westlaw, LexisNexis
- Authentication: OAuth2, SAML, API keys as required

## Components

1. **Connector drivers** (`integrations/` package) – Python classes encapsulating vendor-specific logic.
2. **Configuration storage** – new `external_connectors` DB table to keep organization-specific credentials.
3. **Ingestion extension** – `DataIngestionService.ingest_from_connector` and relevant tasks.
4. **UI enhancements** – admin pages for adding/manage connectors (not yet implemented).
5. **Security & secrets** – credentials stored encrypted or via secrets manager; token refreshing.

## Implementation Plan

- [ ] Define connector interface and factory (done)
- [ ] Stub connectors and tests (done)
- [ ] Add DB schema for connector configurations (done)
- [ ] Extend ingestion workflow to use connectors (stub added)
- [ ] Create admin endpoints for CRUD operations on connectors
- [ ] Build sample integrations and documentation for each vendor
- [ ] Write unit and integration tests with mocking and sandbox APIs
- [ ] Update deployment docs with environment variables for credentials

## Risks

- Vendors often change APIs; maintain version compatibility
- Authentication complexity (SAML flows, multi‑factor) may require special handling
- Licenses may restrict automated access or require extra fees

## Success Criteria

- Able to ingest documents via iManage and NetDocuments using mock credentials
- Able to export a simple search from a Relativity workspace
- Optional: RAG responses augmented with Westlaw citations

## Milestones

- **M1:** DMS connectors functional in dev environment
- **M2:** E-discovery connector tested with sandbox data
- **M3:** Optional legal research integration available for experiments


---
