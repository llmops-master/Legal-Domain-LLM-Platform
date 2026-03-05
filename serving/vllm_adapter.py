"""vLLM adapter shim for the serving layer.

This file provides a lightweight adapter interface to vLLM if installed.
When vLLM is not available, the adapter raises a descriptive error so
the serving layer can fall back to `mock` behavior.
"""
import logging
import os
from typing import AsyncGenerator, Dict, Optional

logger = logging.getLogger(__name__)


class VLLMAdapter:
    def __init__(self, model_uri: Optional[str] = None):
        self.model_uri = model_uri or os.environ.get("SERVE_MODEL_URI")
        self.available = False
        self.client = None
        try:
            # Lazy import to avoid hard dependency during development
            import vllm  # type: ignore

            self.vllm = vllm
            self.available = True
            logger.info("vLLM is available for serving")
        except Exception:
            logger.warning("vLLM not installed or failed to import; running in fallback mode")
            self.vllm = None

    def start(self):
        """Start or initialize runtime resources if needed."""
        if not self.available:
            raise RuntimeError("vLLM is not available in this environment")
        # Placeholder: initialize vLLM client/session here

    def predict_sync(self, prompt: str, **kwargs) -> str:
        """Synchronous prediction wrapper. Returns generated text."""
        if not self.available:
            raise RuntimeError("vLLM is not available; cannot serve sync predictions")
        # Placeholder for real vLLM usage; implement actual call in deploy
        # Example: create a vllm.Client and call generate
        return "[vLLM GENERATED (stub)] " + prompt

    def predict_stream(self, prompt: str, **kwargs) -> AsyncGenerator[bytes, None]:
        """Asynchronous streaming generator yielding bytes for StreamingResponse.

        This stub simulates streaming by yielding the prompt tokens.
        Replace with vLLM streaming generator in production.
        """
        async def _gen():
            for chunk in (prompt + " ").split():
                yield (chunk + " ").encode("utf-8")

        return _gen()
