"""Model metadata and versioning - tracks model versions, metrics, and lineage"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import json
from pathlib import Path

logger = logging.getLogger(__name__)

class ModelStatus(Enum):
    """Model status"""
    CREATED = "created"
    TRAINING = "training"
    EVALUATING = "evaluating"
    EVALUATED = "evaluated"
    STAGED = "staged"
    PRODUCTION = "production"
    ARCHIVED = "archived"
    DEPRECATED = "deprecated"

@dataclass
class ModelMetrics:
    """Model evaluation metrics"""
    f1_score: float
    accuracy: float
    precision: float
    recall: float
    hallucination_rate: float
    inference_latency_ms: float
    throughput_tokens_per_sec: float

@dataclass
class TrainingMetadata:
    """Training run metadata"""
    training_duration_hours: float
    total_tokens_processed: int
    learning_rate: float
    batch_size: int
    num_epochs: int
    lora_r: int
    lora_alpha: int
    quantization_bits: int
    dataset_size: int
    data_hash: str  # Hash of training data for reproducibility

@dataclass
class ModelVersion:
    """Complete model version information"""
    name: str
    version: str  # Semantic versioning: major.minor.patch
    created_at: datetime
    updated_at: datetime
    status: ModelStatus
    base_model: str  # e.g., "meta-llama/Llama-2-13b"
    fine_tune_type: str  # e.g., "qlora"
    metrics: Optional[ModelMetrics] = None
    training_metadata: Optional[TrainingMetadata] = None
    parent_version: Optional[str] = None
    description: str = ""
    tags: Dict[str, str] = None
    lineage: Dict[str, str] = None  # Tracks training data, base model, etc.
    deployment_history: List[Dict] = None
    created_by: str = "system"

class ModelVersionManager:
    """Manages model versioning and metadata"""
    
    def __init__(self, metadata_dir: str = "./model_metadata"):
        self.metadata_dir = Path(metadata_dir)
        self.metadata_dir.mkdir(parents=True, exist_ok=True)
        self.versions: Dict[str, List[ModelVersion]] = {}
    
    def create_version(
        self,
        model_name: str,
        base_model: str,
        fine_tune_type: str = "qlora",
        description: str = "",
        parent_version: Optional[str] = None
    ) -> ModelVersion:
        """Create new model version"""
        try:
            logger.info(f"Creating new version for {model_name}")
            
            now = datetime.now()
            
            # Determine version number
            versions = self.versions.get(model_name, [])
            if versions:
                # Increment patch version
                last_version = versions[-1].version
                major, minor, patch = map(int, last_version.split("."))
                new_version = f"{major}.{minor}.{patch + 1}"
            else:
                new_version = "1.0.0"
            
            version = ModelVersion(
                name=model_name,
                version=new_version,
                created_at=now,
                updated_at=now,
                status=ModelStatus.CREATED,
                base_model=base_model,
                fine_tune_type=fine_tune_type,
                description=description,
                parent_version=parent_version,
                tags={},
                lineage={
                    "base_model": base_model,
                    "fine_tune_type": fine_tune_type,
                    "created_at": now.isoformat()
                },
                deployment_history=[]
            )
            
            # Store version
            if model_name not in self.versions:
                self.versions[model_name] = []
            self.versions[model_name].append(version)
            
            # Save to disk
            self._save_version(version)
            
            logger.info(f"Created version: {model_name} v{new_version}")
            return version
        except Exception as e:
            logger.error(f"Version creation failed: {e}")
            raise
    
    def add_training_metadata(
        self,
        model_name: str,
        version: str,
        metadata: TrainingMetadata
    ) -> bool:
        """Add training metadata to version"""
        try:
            model_version = self.get_version(model_name, version)
            if not model_version:
                logger.error(f"Version not found: {model_name} v{version}")
                return False
            
            model_version.training_metadata = metadata
            model_version.updated_at = datetime.now()
            model_version.status = ModelStatus.TRAINING
            
            self._save_version(model_version)
            logger.info(f"Added training metadata to {model_name} v{version}")
            return True
        except Exception as e:
            logger.error(f"Failed to add training metadata: {e}")
            return False
    
    def add_metrics(
        self,
        model_name: str,
        version: str,
        metrics: ModelMetrics
    ) -> bool:
        """Add evaluation metrics to version"""
        try:
            model_version = self.get_version(model_name, version)
            if not model_version:
                logger.error(f"Version not found: {model_name} v{version}")
                return False
            
            model_version.metrics = metrics
            model_version.updated_at = datetime.now()
            model_version.status = ModelStatus.EVALUATED
            
            self._save_version(model_version)
            logger.info(f"Added metrics to {model_name} v{version}")
            return True
        except Exception as e:
            logger.error(f"Failed to add metrics: {e}")
            return False
    
    def update_status(
        self,
        model_name: str,
        version: str,
        status: ModelStatus
    ) -> bool:
        """Update model version status"""
        try:
            model_version = self.get_version(model_name, version)
            if not model_version:
                logger.error(f"Version not found: {model_name} v{version}")
                return False
            
            model_version.status = status
            model_version.updated_at = datetime.now()
            
            self._save_version(model_version)
            logger.info(f"Updated status: {model_name} v{version} -> {status.value}")
            return True
        except Exception as e:
            logger.error(f"Failed to update status: {e}")
            return False
    
    def add_deployment_record(
        self,
        model_name: str,
        version: str,
        stage: str,
        deployment_id: str,
        success: bool
    ) -> bool:
        """Record deployment"""
        try:
            model_version = self.get_version(model_name, version)
            if not model_version:
                logger.error(f"Version not found: {model_name} v{version}")
                return False
            
            deployment_record = {
                "stage": stage,
                "deployment_id": deployment_id,
                "timestamp": datetime.now().isoformat(),
                "success": success
            }
            
            model_version.deployment_history.append(deployment_record)
            model_version.updated_at = datetime.now()
            
            if stage == "production" and success:
                model_version.status = ModelStatus.PRODUCTION
            
            self._save_version(model_version)
            logger.info(f"Recorded deployment: {model_name} v{version} -> {stage}")
            return True
        except Exception as e:
            logger.error(f"Failed to record deployment: {e}")
            return False
    
    def add_tags(
        self,
        model_name: str,
        version: str,
        tags: Dict[str, str]
    ) -> bool:
        """Add tags to model version"""
        try:
            model_version = self.get_version(model_name, version)
            if not model_version:
                logger.error(f"Version not found: {model_name} v{version}")
                return False
            
            model_version.tags.update(tags)
            model_version.updated_at = datetime.now()
            
            self._save_version(model_version)
            logger.info(f"Added tags to {model_name} v{version}")
            return True
        except Exception as e:
            logger.error(f"Failed to add tags: {e}")
            return False
    
    def get_version(
        self,
        model_name: str,
        version: str
    ) -> Optional[ModelVersion]:
        """Get specific model version"""
        try:
            versions = self.versions.get(model_name, [])
            for v in versions:
                if v.version == version:
                    return v
            
            # Try to load from disk
            return self._load_version(model_name, version)
        except Exception as e:
            logger.error(f"Failed to get version: {e}")
            return None
    
    def get_latest_version(self, model_name: str) -> Optional[ModelVersion]:
        """Get latest model version"""
        try:
            versions = self.versions.get(model_name, [])
            if not versions:
                # Try to load from disk
                files = list(self.metadata_dir.glob(f"{model_name}_*.json"))
                if files:
                    # Load all versions from disk
                    for file in files:
                        with open(file, "r") as f:
                            data = json.load(f)
                            # Convert back to ModelVersion
                            pass
            
            return versions[-1] if versions else None
        except Exception as e:
            logger.error(f"Failed to get latest version: {e}")
            return None
    
    def list_versions(self, model_name: str) -> List[ModelVersion]:
        """List all versions of a model"""
        try:
            return self.versions.get(model_name, [])
        except Exception as e:
            logger.error(f"Failed to list versions: {e}")
            return []
    
    def get_version_lineage(
        self,
        model_name: str,
        version: str
    ) -> Optional[Dict[str, Any]]:
        """Get full lineage for a version (what created it)"""
        try:
            model_version = self.get_version(model_name, version)
            if not model_version:
                return None
            
            lineage = {
                "version": version,
                "created_at": model_version.created_at.isoformat(),
                "base_model": model_version.base_model,
                "fine_tune_type": model_version.fine_tune_type,
                "parent_version": model_version.parent_version,
                "training_metadata": asdict(model_version.training_metadata) if model_version.training_metadata else None,
                "full_lineage": model_version.lineage
            }
            
            return lineage
        except Exception as e:
            logger.error(f"Failed to get lineage: {e}")
            return None
    
    def compare_versions(
        self,
        model_name: str,
        version1: str,
        version2: str
    ) -> Optional[Dict[str, Any]]:
        """Compare two model versions"""
        try:
            v1 = self.get_version(model_name, version1)
            v2 = self.get_version(model_name, version2)
            
            if not v1 or not v2:
                logger.error("One or both versions not found")
                return None
            
            comparison = {
                "version1": version1,
                "version2": version2,
                "metrics_diff": None,
                "training_diff": None,
                "improvement": None
            }
            
            # Compare metrics
            if v1.metrics and v2.metrics:
                comparison["metrics_diff"] = {
                    "f1_score_improvement": v2.metrics.f1_score - v1.metrics.f1_score,
                    "latency_improvement_ms": v1.metrics.inference_latency_ms - v2.metrics.inference_latency_ms,
                }
                
                # Overall improvement
                if v2.metrics.f1_score > v1.metrics.f1_score:
                    comparison["improvement"] = "better"
                elif v2.metrics.f1_score < v1.metrics.f1_score:
                    comparison["improvement"] = "worse"
                else:
                    comparison["improvement"] = "same"
            
            return comparison
        except Exception as e:
            logger.error(f"Failed to compare versions: {e}")
            return None
    
    def _save_version(self, version: ModelVersion) -> bool:
        """Save version metadata to disk"""
        try:
            filename = f"{version.name}_{version.version.replace('.', '_')}.json"
            filepath = self.metadata_dir / filename
            
            data = {
                "name": version.name,
                "version": version.version,
                "created_at": version.created_at.isoformat(),
                "updated_at": version.updated_at.isoformat(),
                "status": version.status.value,
                "base_model": version.base_model,
                "fine_tune_type": version.fine_tune_type,
                "description": version.description,
                "parent_version": version.parent_version,
                "tags": version.tags,
                "lineage": version.lineage,
                "deployment_history": version.deployment_history,
                "created_by": version.created_by,
                "metrics": asdict(version.metrics) if version.metrics else None,
                "training_metadata": asdict(version.training_metadata) if version.training_metadata else None
            }
            
            with open(filepath, "w") as f:
                json.dump(data, f, indent=2)
            
            logger.debug(f"Saved version metadata: {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to save version metadata: {e}")
            return False
    
    def _load_version(
        self,
        model_name: str,
        version: str
    ) -> Optional[ModelVersion]:
        """Load version metadata from disk"""
        try:
            filename = f"{model_name}_{version.replace('.', '_')}.json"
            filepath = self.metadata_dir / filename
            
            if not filepath.exists():
                return None
            
            with open(filepath, "r") as f:
                data = json.load(f)
            
            version_obj = ModelVersion(
                name=data["name"],
                version=data["version"],
                created_at=datetime.fromisoformat(data["created_at"]),
                updated_at=datetime.fromisoformat(data["updated_at"]),
                status=ModelStatus(data["status"]),
                base_model=data["base_model"],
                fine_tune_type=data["fine_tune_type"],
                description=data.get("description", ""),
                parent_version=data.get("parent_version"),
                tags=data.get("tags", {}),
                lineage=data.get("lineage", {}),
                deployment_history=data.get("deployment_history", []),
                created_by=data.get("created_by", "system")
            )
            
            logger.debug(f"Loaded version metadata: {filepath}")
            return version_obj
        except Exception as e:
            logger.error(f"Failed to load version metadata: {e}")
            return None
