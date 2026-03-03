"""ML module - Model fine-tuning, evaluation, registry, and deployment"""

from ml.base_models import BaseModelManager, ModelSize, ModelVersion
from ml.qlora_trainer import QLoRATrainer, QLoRAConfig, LoRAConfig
from ml.evaluator import LegalBenchmarkEvaluator, EvaluationMetric
from ml.model_registry import ModelRegistry
from ml.training_orchestrator import TrainingPipeline, TrainingConfig
from ml.retraining_triggers import RetrainingTriggers, TriggerEvent, TriggerType
from ml.inference import InferenceWrapper, InferenceRequest, InferenceResponse
from ml.deployment import DeploymentManager, DeploymentConfig, DeploymentStage
from ml.model_metadata import ModelVersionManager, ModelMetrics, TrainingMetadata

__all__ = [
    "BaseModelManager",
    "ModelSize",
    "ModelVersion",
    "QLoRATrainer",
    "QLoRAConfig",
    "LoRAConfig",
    "LegalBenchmarkEvaluator",
    "EvaluationMetric",
    "ModelRegistry",
    "TrainingPipeline",
    "TrainingConfig",
    "RetrainingTriggers",
    "TriggerEvent",
    "TriggerType",
    "InferenceWrapper",
    "InferenceRequest",
    "InferenceResponse",
    "DeploymentManager",
    "DeploymentConfig",
    "DeploymentStage",
    "ModelVersionManager",
    "ModelMetrics",
    "TrainingMetadata",
]
