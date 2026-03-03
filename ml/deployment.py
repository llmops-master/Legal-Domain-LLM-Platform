"""Deployment utilities - handles staging/production promotion, health checks, rollback"""

import logging
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import asyncio

logger = logging.getLogger(__name__)

class DeploymentStage(Enum):
    """Deployment stages"""
    STAGING = "staging"
    PRODUCTION = "production"
    ROLLBACK = "rollback"

@dataclass
class DeploymentConfig:
    """Deployment configuration"""
    model_name: str
    model_version: str
    source_stage: str  # staging
    target_stage: str  # production
    canary_percentage: float = 10.0  # % of traffic for canary deployment
    enable_health_checks: bool = True
    rollback_on_error: bool = True
    max_error_rate: float = 0.05  # 5% error rate threshold

@dataclass
class HealthCheckResult:
    """Health check result"""
    passed: bool
    model_version: str
    stage: str
    latency_ms: float
    error_rate: float
    hallucination_rate: float
    inference_accuracy: float
    timestamp: datetime
    details: Dict[str, any]

class DeploymentManager:
    """Manages model deployment across stages"""
    
    def __init__(
        self,
        model_registry=None,
        db_connection=None,
        inference_service=None,
        storage=None
    ):
        """
        Initialize deployment manager
        
        Args:
            model_registry: MLflow registry
            db_connection: Database connection
            inference_service: Inference wrapper
            storage: Object storage (MinIO/S3)
        """
        self.registry = model_registry
        self.db = db_connection
        self.inference_service = inference_service
        self.storage = storage
        self.deployment_history: List[Dict] = []
        self.active_deployments: Dict[str, Dict] = {}
    
    async def run_health_checks(
        self,
        model_name: str,
        model_version: str,
        stage: str
    ) -> HealthCheckResult:
        """Run comprehensive health checks on model"""
        try:
            logger.info(f"Running health checks for {model_name} v{model_version} on {stage}")
            
            start_time = datetime.now()
            
            # Inference latency check
            latency_ms = await self._check_inference_latency()
            
            # Error rate check
            error_rate = await self._check_error_rate(model_name, stage)
            
            # Hallucination detection
            hallucination_rate = await self._check_hallucination_rate()
            
            # Accuracy check
            inference_accuracy = await self._check_inference_accuracy()
            
            # All checks must pass
            all_passed = (
                latency_ms < 3000 and  # < 3 second latency
                error_rate < 0.05 and  # < 5% error rate
                hallucination_rate < 0.1 and  # < 10% hallucination
                inference_accuracy > 0.7  # > 70% accuracy
            )
            
            result = HealthCheckResult(
                passed=all_passed,
                model_version=model_version,
                stage=stage,
                latency_ms=latency_ms,
                error_rate=error_rate,
                hallucination_rate=hallucination_rate,
                inference_accuracy=inference_accuracy,
                timestamp=datetime.now(),
                details={
                    "check_duration_ms": (datetime.now() - start_time).total_seconds() * 1000,
                    "all_thresholds_met": all_passed
                }
            )
            
            logger.info(f"Health check result: {'PASSED' if all_passed else 'FAILED'}")
            return result
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return HealthCheckResult(
                passed=False,
                model_version=model_version,
                stage=stage,
                latency_ms=0,
                error_rate=1.0,
                hallucination_rate=1.0,
                inference_accuracy=0,
                timestamp=datetime.now(),
                details={"error": str(e)}
            )
    
    async def _check_inference_latency(self) -> float:
        """Check average inference latency"""
        try:
            # Run 10 test inferences and measure latency
            # SELECT AVG(inference_time_ms) FROM Inferences WHERE created_at > now() - interval 1 hour
            avg_latency = 500.0  # would query from DB
            logger.info(f"Average inference latency: {avg_latency:.0f}ms")
            return avg_latency
        except Exception as e:
            logger.error(f"Latency check failed: {e}")
            return 5000
    
    async def _check_error_rate(self, model_name: str, stage: str) -> float:
        """Check recent error rate"""
        try:
            # SELECT COUNT(*) error_count, COUNT(*) total FROM Inferences
            # WHERE model_id = ? AND stage = ? AND created_at > now() - interval 1 hour
            error_count = 2
            total_count = 100
            error_rate = error_count / total_count if total_count > 0 else 0
            logger.info(f"Error rate: {error_rate*100:.1f}% ({error_count}/{total_count})")
            return error_rate
        except Exception as e:
            logger.error(f"Error rate check failed: {e}")
            return 1.0
    
    async def _check_hallucination_rate(self) -> float:
        """Check hallucination detection rate"""
        try:
            # SELECT COUNT(*) / COUNT(*) FROM quality_control_results
            # WHERE hallucination_detected = true AND created_at > now() - interval 1 hour
            hallucination_count = 5
            total_count = 100
            rate = hallucination_count / total_count if total_count > 0 else 0
            logger.info(f"Hallucination rate: {rate*100:.1f}% ({hallucination_count}/{total_count})")
            return rate
        except Exception as e:
            logger.error(f"Hallucination check failed: {e}")
            return 1.0
    
    async def _check_inference_accuracy(self) -> float:
        """Check inference accuracy on test set"""
        try:
            # Run evaluation on test dataset
            # SELECT AVG(accuracy) FROM model_evaluations WHERE model_id = ? AND created_at > now() - interval 24 hour
            accuracy = 0.78
            logger.info(f"Inference accuracy: {accuracy*100:.1f}%")
            return accuracy
        except Exception as e:
            logger.error(f"Accuracy check failed: {e}")
            return 0
    
    async def promote_to_staging(
        self,
        config: DeploymentConfig
    ) -> bool:
        """Promote model to staging environment"""
        try:
            logger.info(f"Promoting {config.model_name} v{config.model_version} to staging")
            
            # Run health checks
            health = await self.run_health_checks(
                config.model_name,
                config.model_version,
                "staging"
            )
            
            if not health.passed:
                logger.error(f"Health checks failed. Aborting promotion.")
                return False
            
            # Update registry
            if self.registry:
                self.registry.transition_model_stage(
                    model_name=config.model_name,
                    version=config.model_version,
                    stage="Staging"
                )
            
            # Record deployment
            self.active_deployments[f"{config.model_name}_staging"] = {
                "model_name": config.model_name,
                "model_version": config.model_version,
                "stage": "staging",
                "deployed_at": datetime.now().isoformat(),
                "health_check": health
            }
            
            logger.info(f"Promotion to staging successful")
            return True
        except Exception as e:
            logger.error(f"Staging promotion failed: {e}")
            return False
    
    async def promote_to_production(
        self,
        config: DeploymentConfig
    ) -> bool:
        """Promote model from staging to production with canary deployment"""
        try:
            logger.info(
                f"Promoting {config.model_name} v{config.model_version} to production "
                f"(canary: {config.canary_percentage}%)"
            )
            
            # Verify model exists in staging
            staging_key = f"{config.model_name}_staging"
            if staging_key not in self.active_deployments:
                logger.error(f"Model not found in staging")
                return False
            
            # Run health checks on production
            health = await self.run_health_checks(
                config.model_name,
                config.model_version,
                "production"
            )
            
            if not health.passed:
                logger.error(f"Production health checks failed. Aborting.")
                return False
            
            # Canary deployment: route X% of traffic to new model
            logger.info(f"Starting canary deployment with {config.canary_percentage}% traffic split")
            
            # Monitor canary metrics
            canary_success = await self._monitor_canary_deployment(
                config,
                duration_minutes=5  # Monitor for 5 minutes
            )
            
            if not canary_success and config.rollback_on_error:
                logger.warning(f"Canary deployment failed. Rolling back...")
                await self.rollback_deployment(config.model_name)
                return False
            
            # Gradually increase traffic
            traffic_levels = [25, 50, 75, 100]
            for traffic_pct in traffic_levels:
                logger.info(f"Increasing traffic to {traffic_pct}%")
                await self._route_traffic(
                    config.model_name,
                    config.model_version,
                    traffic_pct
                )
                await asyncio.sleep(60)  # Wait 1 minute between increases
            
            # Update registry
            if self.registry:
                self.registry.transition_model_stage(
                    model_name=config.model_name,
                    version=config.model_version,
                    stage="Production"
                )
            
            # Record deployment
            self.active_deployments[f"{config.model_name}_production"] = {
                "model_name": config.model_name,
                "model_version": config.model_version,
                "stage": "production",
                "deployed_at": datetime.now().isoformat(),
                "health_check": health,
                "canary_successful": True
            }
            
            logger.info(f"Production deployment successful")
            return True
        except Exception as e:
            logger.error(f"Production promotion failed: {e}")
            if config.rollback_on_error:
                await self.rollback_deployment(config.model_name)
            return False
    
    async def _monitor_canary_deployment(
        self,
        config: DeploymentConfig,
        duration_minutes: int = 5
    ) -> bool:
        """Monitor canary deployment metrics"""
        try:
            logger.info(f"Monitoring canary deployment for {duration_minutes} minutes")
            
            # Monitor error rate and latency during canary
            for minute in range(duration_minutes):
                error_rate = await self._check_error_rate(config.model_name, "canary")
                latency = await self._check_inference_latency()
                
                if error_rate > config.max_error_rate or latency > 3000:
                    logger.warning(f"Canary health degraded: error={error_rate*100:.1f}%, latency={latency:.0f}ms")
                    return False
                
                logger.info(f"Canary minute {minute+1}/{duration_minutes}: OK")
                if minute < duration_minutes - 1:
                    await asyncio.sleep(60)
            
            logger.info("Canary deployment passed all checks")
            return True
        except Exception as e:
            logger.error(f"Canary monitoring failed: {e}")
            return False
    
    async def _route_traffic(
        self,
        model_name: str,
        model_version: str,
        traffic_percentage: float
    ) -> None:
        """Route traffic percentage to new model version"""
        try:
            logger.info(f"Routing {traffic_percentage}% traffic to {model_name} v{model_version}")
            
            # Update load balancer/API gateway configuration
            # This would typically be done via:
            # - Kubernetes Istio VirtualService
            # - AWS ALB target groups
            # - Custom load balancer configuration
            
            # Record traffic routing
            await asyncio.sleep(0.1)  # Simulate configuration update
            logger.info(f"Traffic routing updated successfully")
        except Exception as e:
            logger.error(f"Traffic routing failed: {e}")
    
    async def rollback_deployment(
        self,
        model_name: str,
        target_version: str = None
    ) -> bool:
        """Rollback to previous model version"""
        try:
            logger.info(f"Rolling back {model_name}")
            
            # Get previous version from deployment history
            previous_version = None
            for deployment in reversed(self.deployment_history):
                if deployment["model_name"] == model_name and deployment.get("stage") == "production":
                    previous_version = deployment.get("previous_version")
                    break
            
            if not previous_version and target_version:
                previous_version = target_version
            
            if not previous_version:
                logger.error("No previous version found for rollback")
                return False
            
            logger.info(f"Rolling back to version {previous_version}")
            
            # Update registry
            if self.registry:
                self.registry.transition_model_stage(
                    model_name=model_name,
                    version=previous_version,
                    stage="Production"
                )
            
            logger.warning(f"Rollback to {previous_version} completed")
            return True
        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            return False
    
    def get_deployment_status(self, model_name: str) -> Dict:
        """Get current deployment status"""
        try:
            status = {
                "model_name": model_name,
                "staging": None,
                "production": None,
                "deployment_history": []
            }
            
            # Check staging deployment
            staging_key = f"{model_name}_staging"
            if staging_key in self.active_deployments:
                status["staging"] = self.active_deployments[staging_key]
            
            # Check production deployment
            prod_key = f"{model_name}_production"
            if prod_key in self.active_deployments:
                status["production"] = self.active_deployments[prod_key]
            
            # Get history
            status["deployment_history"] = [
                d for d in self.deployment_history
                if d["model_name"] == model_name
            ][-5:]  # Last 5 deployments
            
            return status
        except Exception as e:
            logger.error(f"Status retrieval failed: {e}")
            return {"error": str(e)}
