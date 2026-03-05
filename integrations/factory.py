"""Factory for retrieving connector classes by name."""

from typing import Type, Dict

from .dms.imanage import IManageConnector
from .dms.netdocuments import NetDocumentsConnector
from .ediscovery.relativity import RelativityConnector
from .legal_research.westlaw import WestlawConnector
from .legal_research.lexisnexis import LexisNexisConnector

CONNECTOR_REGISTRY: Dict[str, Type] = {
    "imanage": IManageConnector,
    "netdocuments": NetDocumentsConnector,
    "relativity": RelativityConnector,
    "westlaw": WestlawConnector,
    "lexisnexis": LexisNexisConnector,
}


def get_connector(name: str, **kwargs):
    """Return an instance of the requested connector.

    Raises KeyError if name is not registered.
    """
    cls = CONNECTOR_REGISTRY[name]
    return cls(**kwargs)
