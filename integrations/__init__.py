"""Integration adapters package."""

# Optionally export connector classes here for convenience
from .dms.imanage import IManageConnector
from .dms.netdocuments import NetDocumentsConnector
from .ediscovery.relativity import RelativityConnector
from .legal_research.westlaw import WestlawConnector

__all__ = [
    "IManageConnector",
    "NetDocumentsConnector",
    "RelativityConnector",
    "WestlawConnector",
]
