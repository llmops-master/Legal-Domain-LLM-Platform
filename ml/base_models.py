"""Base model utilities for LLaMA 2/3 models"""

import logging
import os
from enum import Enum
from typing import Optional, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)

class ModelSize(str, Enum):
    """Model size variants"""
    SMALL = "7b"
    MEDIUM = "13b"
    LARGE = "70b"

class ModelVersion(str, Enum):
    """LLaMA versions"""
    LLAMA2 = "llama-2"
    LLAMA3 = "llama-3"

@dataclass
class ModelConfig:
    """Base model configuration"""
    model_id: str
    version: str
    size: str
    base_model: str
    hf_repo_id: str  # Hugging Face repo
    context_length: int
    hidden_size: int
    num_layers: int
    num_attention_heads: int
    vocab_size: int

# Model registry
MODEL_REGISTRY = {
    "llama-2-7b": ModelConfig(
        model_id="llama-2-7b",
        version=ModelVersion.LLAMA2,
        size=ModelSize.SMALL,
        base_model="meta-llama/Llama-2-7b-hf",
        hf_repo_id="meta-llama/Llama-2-7b-hf",
        context_length=4096,
        hidden_size=4096,
        num_layers=32,
        num_attention_heads=32,
        vocab_size=32000,
    ),
    "llama-2-13b": ModelConfig(
        model_id="llama-2-13b",
        version=ModelVersion.LLAMA2,
        size=ModelSize.MEDIUM,
        base_model="meta-llama/Llama-2-13b-hf",
        hf_repo_id="meta-llama/Llama-2-13b-hf",
        context_length=4096,
        hidden_size=5120,
        num_layers=40,
        num_attention_heads=40,
        vocab_size=32000,
    ),
    "llama-2-70b": ModelConfig(
        model_id="llama-2-70b",
        version=ModelVersion.LLAMA2,
        size=ModelSize.LARGE,
        base_model="meta-llama/Llama-2-70b-hf",
        hf_repo_id="meta-llama/Llama-2-70b-hf",
        context_length=4096,
        hidden_size=8192,
        num_layers=80,
        num_attention_heads=64,
        vocab_size=32000,
    ),
    "llama-3-8b": ModelConfig(
        model_id="llama-3-8b",
        version=ModelVersion.LLAMA3,
        size=ModelSize.SMALL,
        base_model="meta-llama/Meta-Llama-3-8B",
        hf_repo_id="meta-llama/Meta-Llama-3-8B",
        context_length=8192,
        hidden_size=4096,
        num_layers=32,
        num_attention_heads=32,
        vocab_size=128256,
    ),
    "llama-3-70b": ModelConfig(
        model_id="llama-3-70b",
        version=ModelVersion.LLAMA3,
        size=ModelSize.LARGE,
        base_model="meta-llama/Meta-Llama-3-70B",
        hf_repo_id="meta-llama/Meta-Llama-3-70B",
        context_length=8192,
        hidden_size=8192,
        num_layers=80,
        num_attention_heads=64,
        vocab_size=128256,
    ),
}

class BaseModelManager:
    """Manage base model selection and initialization"""
    
    def __init__(self, cache_dir: str = "./models"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
    
    def get_model_config(self, model_id: str) -> Optional[ModelConfig]:
        """Get model configuration by ID"""
        if model_id not in MODEL_REGISTRY:
            logger.error(f"Model {model_id} not found in registry")
            return None
        return MODEL_REGISTRY[model_id]
    
    def get_available_models(self) -> Dict[str, ModelConfig]:
        """Get all available models"""
        return MODEL_REGISTRY
    
    def download_model(self, model_id: str, token: Optional[str] = None) -> bool:
        """Download model from Hugging Face"""
        try:
            from transformers import AutoTokenizer, AutoModelForCausalLM
            
            config = self.get_model_config(model_id)
            if not config:
                return False
            
            logger.info(f"Downloading {model_id}...")
            
            # Download tokenizer
            tokenizer = AutoTokenizer.from_pretrained(
                config.hf_repo_id,
                token=token,
                cache_dir=self.cache_dir,
            )
            
            # Download model (this is large, so just verify it's accessible)
            model = AutoModelForCausalLM.from_pretrained(
                config.hf_repo_id,
                token=token,
                cache_dir=self.cache_dir,
                device_map="auto",
                torch_dtype="auto",
            )
            
            logger.info(f"Successfully downloaded {model_id}")
            return True
        except Exception as e:
            logger.error(f"Download failed: {e}")
            return False
    
    def get_model_size_gb(self, model_id: str) -> float:
        """Estimate model size in GB"""
        config = self.get_model_config(model_id)
        if not config:
            return 0.0
        
        # Rough estimation: each parameter ≈ 2-4 bytes depending on precision
        # For 16-bit: ~2 bytes per param, for 32-bit: ~4 bytes
        params = config.hidden_size * config.num_layers
        return (params * 4) / (1024 ** 3)  # Estimate for 32-bit
    
    def get_model_requirements(self, model_id: str) -> Dict[str, Any]:
        """Get hardware/memory requirements for a model"""
        config = self.get_model_config(model_id)
        if not config:
            return {}
        
        size_gb = self.get_model_size_gb(model_id)
        
        return {
            "model_id": model_id,
            "model_size_gb": round(size_gb, 2),
            "estimated_vram_gb": round(size_gb * 1.3, 2),  # 30% overhead
            "recommended_gpus": self._get_gpu_count(config.size),
            "min_cpu_ram_gb": 16,
            "context_length": config.context_length,
        }
    
    @staticmethod
    def _get_gpu_count(size: str) -> int:
        """Recommend GPU count based on model size"""
        recommendations = {
            ModelSize.SMALL: 1,
            ModelSize.MEDIUM: 2,
            ModelSize.LARGE: 4,
        }
        return recommendations.get(size, 1)

    def list_models(self) -> None:
        """Print available models with requirements"""
        print("\n" + "="*80)
        print("Available Base Models".center(80))
        print("="*80)
        
        for model_id, config in MODEL_REGISTRY.items():
            requirements = self.get_model_requirements(model_id)
            print(f"\nModel: {model_id}")
            print(f"  Version: {config.version}")
            print(f"  Size: {requirements['model_size_gb']}GB")
            print(f"  Recommended GPUs: {requirements['recommended_gpus']}")
            print(f"  Context Length: {config.context_length}")
            print(f"  Vocab Size: {config.vocab_size}")
