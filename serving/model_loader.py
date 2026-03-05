import os
import logging
from typing import Dict

from ml.model_registry import ModelRegistry

logger = logging.getLogger(__name__)


class ServingModelLoader:
    """Lightweight adapter to resolve model URIs from MLflow and prepare loaders.

    Note: actual heavy model loading into vLLM/Triton is environment-specific and
    outside this scaffold. This class centralizes MLflow lookups and provides
    a consistent interface for the serving layer.
    """

    def __init__(self, tracking_uri: str = None):
        tracking_uri = tracking_uri or os.environ.get("MLFLOW_TRACKING_URI", "http://localhost:5000")
        self.registry = ModelRegistry(tracking_uri=tracking_uri)

    def get_model_uri(self, model_name: str, stage: str = "Staging") -> str:
        """Return MLflow model URI (models:/Name/Stage)."""
        uri = f"models:/{model_name}/{stage}"
        logger.info(f"Resolved model uri: {uri}")
        return uri

    def load_model(self, model_name: str, stage: str = "Staging", mode: str = "mock") -> Dict:
        """Prepare model for serving. For `mock` mode returns metadata only.

        For production modes (`vllm`, `triton`) this method should orchestrate
        actual model download and runtime initialization.
        """
        uri = self.get_model_uri(model_name, stage)
        logger.info(f"Loading model {model_name} ({stage}) in mode {mode}")

        if mode == "mock":
            return {"model_name": model_name, "stage": stage, "uri": uri, "mode": "mock"}

        # Placeholder: extend to support vLLM/Triton loaders
        return {"model_name": model_name, "stage": stage, "uri": uri, "mode": mode}
