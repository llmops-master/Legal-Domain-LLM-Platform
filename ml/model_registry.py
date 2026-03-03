"""MLflow model registry integration for version control and tracking"""

import logging
import json
from typing import Dict, Any, Optional
from datetime import datetime
import mlflow
from mlflow.tracking import MlflowClient

logger = logging.getLogger(__name__)

class ModelRegistry:
    """MLflow-based model registry manager"""
    
    def __init__(self, tracking_uri: str = "http://localhost:5000"):
        self.tracking_uri = tracking_uri
        mlflow.set_tracking_uri(tracking_uri)
        self.client = MlflowClient(tracking_uri)
    
    def create_experiment(self, experiment_name: str) -> str:
        """Create new MLflow experiment"""
        try:
            experiment_id = mlflow.create_experiment(
                experiment_name,
                tags={"phase": "model_training", "created": datetime.now().isoformat()}
            )
            logger.info(f"Created experiment: {experiment_name}")
            return experiment_id
        except Exception as e:
            logger.error(f"Experiment creation failed: {e}")
            return None
    
    def start_run(self, experiment_name: str, run_name: str) -> str:
        """Start new MLflow run"""
        try:
            mlflow.set_experiment(experiment_name)
            run = mlflow.start_run(run_name=run_name)
            logger.info(f"Started run: {run_name}")
            return run.info.run_id
        except Exception as e:
            logger.error(f"Run creation failed: {e}")
            return None
    
    def log_params(self, params: Dict[str, Any]) -> None:
        """Log training parameters"""
        try:
            for key, value in params.items():
                if isinstance(value, dict):
                    mlflow.log_params({f"{key}_{k}": str(v) for k, v in value.items()})
                else:
                    mlflow.log_param(key, str(value))
            logger.info(f"Logged {len(params)} parameters")
        except Exception as e:
            logger.error(f"Parameter logging failed: {e}")
    
    def log_metrics(self, metrics: Dict[str, float], step: Optional[int] = None) -> None:
        """Log training metrics"""
        try:
            for key, value in metrics.items():
                mlflow.log_metric(key, value, step=step)
            logger.info(f"Logged {len(metrics)} metrics")
        except Exception as e:
            logger.error(f"Metric logging failed: {e}")
    
    def log_model(
        self,
        model: Any,
        model_path: str,
        model_name: str,
        model_type: str = "transformers"
    ) -> None:
        """Log model artifact"""
        try:
            if model_type == "transformers":
                mlflow.transformers.log_model(
                    transformers_model=(model, model.tokenizer if hasattr(model, 'tokenizer') else None),
                    artifact_path=model_path,
                )
            else:
                mlflow.pytorch.log_model(model, model_path)
            
            logger.info(f"Logged model: {model_name}")
        except Exception as e:
            logger.error(f"Model logging failed: {e}")
    
    def log_artifact(self, local_path: str, artifact_path: str = None) -> None:
        """Log artifact file"""
        try:
            mlflow.log_artifact(local_path, artifact_path)
            logger.info(f"Logged artifact: {local_path}")
        except Exception as e:
            logger.error(f"Artifact logging failed: {e}")
    
    def register_model(
        self,
        model_uri: str,
        model_name: str,
        description: str = ""
    ) -> Optional[str]:
        """Register model in registry"""
        try:
            model_details = mlflow.register_model(
                model_uri=model_uri,
                name=model_name,
                tags={"phase": "phase_3", "registered": datetime.now().isoformat()}
            )
            logger.info(f"Registered model: {model_name}")
            return model_details.version
        except Exception as e:
            logger.error(f"Model registration failed: {e}")
            return None
    
    def transition_model_stage(
        self,
        model_name: str,
        version: str,
        stage: str
    ) -> bool:
        """Transition model stage (Staging, Production, Archived)"""
        try:
            self.client.transition_model_version_stage(
                name=model_name,
                version=version,
                stage=stage,
                archive_existing_versions=True if stage == "Production" else False
            )
            logger.info(f"Transitioned {model_name} v{version} to {stage}")
            return True
        except Exception as e:
            logger.error(f"Stage transition failed: {e}")
            return False
    
    def list_models(self) -> list:
        """List all registered models"""
        try:
            return self.client.search_registered_models()
        except Exception as e:
            logger.error(f"Model listing failed: {e}")
            return []
    
    def get_model_version_info(self, model_name: str, version: str) -> Optional[Dict]:
        """Get model version information"""
        try:
            model_version = self.client.get_model_version(model_name, version)
            return {
                "name": model_version.name,
                "version": model_version.version,
                "stage": model_version.current_stage,
                "created_timestamp": model_version.creation_timestamp,
                "updated_timestamp": model_version.last_updated_timestamp,
                "status": model_version.status,
                "status_message": model_version.status_message,
            }
        except Exception as e:
            logger.error(f"Get model info failed: {e}")
            return None
    
    def end_run(self, status: str = "FINISHED") -> None:
        """End current run"""
        try:
            mlflow.end_run(status=status)
            logger.info(f"Ended run with status: {status}")
        except Exception as e:
            logger.error(f"End run failed: {e}")
    
    def log_metadata(self, metadata: Dict[str, Any]) -> None:
        """Log custom metadata"""
        try:
            metadata_json = json.dumps(metadata, indent=2)
            with open("metadata.json", "w") as f:
                f.write(metadata_json)
            self.log_artifact("metadata.json", "metadata")
            logger.info("Logged metadata")
        except Exception as e:
            logger.error(f"Metadata logging failed: {e}")
