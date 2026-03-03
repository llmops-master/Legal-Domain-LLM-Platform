"""Retraining triggers - detects when models need retraining based on feedback, statute updates, performance drift"""

import logging
import asyncio
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import json

logger = logging.getLogger(__name__)

class TriggerType(Enum):
    """Types of retraining triggers"""
    FEEDBACK_THRESHOLD = "feedback_threshold"
    PERFORMANCE_DRIFT = "performance_drift"
    STATUTE_UPDATE = "statute_update"
    SCHEDULED_RETRAIN = "scheduled_retrain"
    INFERENCE_ERROR = "inference_error"

@dataclass
class TriggerEvent:
    """Retraining trigger event"""
    trigger_type: TriggerType
    model_name: str
    severity: str  # low, medium, high, critical
    reason: str
    metadata: Dict[str, any]
    timestamp: datetime
    should_retrain: bool

class RetrainingTriggers:
    """Manages retraining trigger detection and orchestration"""
    
    def __init__(
        self,
        db_connection=None,
        task_queue=None,
        model_registry=None,
        feedback_threshold: int = 100,
        performance_drift_threshold: float = 0.05,
        scheduled_retraining_days: int = 7
    ):
        """
        Initialize retraining triggers
        
        Args:
            db_connection: Database connection for feedback/metrics
            task_queue: Task queue (RabbitMQ/Celery) for async processing
            model_registry: MLflow registry for model tracking
            feedback_threshold: Number of feedback items to trigger retraining
            performance_drift_threshold: % drop in metrics to trigger (e.g., 0.05 = 5%)
            scheduled_retraining_days: Days between automatic retraining
        """
        self.db = db_connection
        self.queue = task_queue
        self.registry = model_registry
        self.feedback_threshold = feedback_threshold
        self.drift_threshold = performance_drift_threshold
        self.retraining_interval = timedelta(days=scheduled_retraining_days)
        self.trigger_callbacks: List[Callable] = []
        self.last_retraining: Dict[str, datetime] = {}
    
    def register_trigger_callback(self, callback: Callable[[TriggerEvent], None]) -> None:
        """Register callback for trigger events"""
        self.trigger_callbacks.append(callback)
        logger.info(f"Registered trigger callback: {callback.__name__}")
    
    async def check_feedback_threshold(self, model_name: str) -> Optional[TriggerEvent]:
        """Check if feedback count exceeds threshold"""
        try:
            logger.info(f"Checking feedback threshold for {model_name}")
            
            # Query pending feedback count from database
            # SELECT COUNT(*) FROM Feedback WHERE model_id = ? AND status = 'pending'
            pending_feedback_count = 0  # would query DB
            
            if pending_feedback_count >= self.feedback_threshold:
                event = TriggerEvent(
                    trigger_type=TriggerType.FEEDBACK_THRESHOLD,
                    model_name=model_name,
                    severity="high",
                    reason=f"{pending_feedback_count} feedback items accumulated (threshold: {self.feedback_threshold})",
                    metadata={
                        "feedback_count": pending_feedback_count,
                        "threshold": self.feedback_threshold,
                        "percentage_over": round((pending_feedback_count / self.feedback_threshold - 1) * 100, 2)
                    },
                    timestamp=datetime.now(),
                    should_retrain=True
                )
                
                logger.warning(f"Feedback threshold triggered for {model_name}: {pending_feedback_count} items")
                return event
            
            logger.info(f"Feedback check passed: {pending_feedback_count}/{self.feedback_threshold}")
            return None
        except Exception as e:
            logger.error(f"Feedback threshold check failed: {e}")
            return None
    
    async def check_performance_drift(self, model_name: str) -> Optional[TriggerEvent]:
        """Check if model performance has drifted significantly"""
        try:
            logger.info(f"Checking performance drift for {model_name}")
            
            # Get baseline metrics from model registry
            # Get current metrics from inference logs
            baseline_f1 = 0.85  # would retrieve from registry
            current_f1 = 0.79   # would compute from recent inferences
            
            drift = (baseline_f1 - current_f1) / baseline_f1
            
            if drift > self.drift_threshold:
                event = TriggerEvent(
                    trigger_type=TriggerType.PERFORMANCE_DRIFT,
                    model_name=model_name,
                    severity="critical" if drift > 0.1 else "high",
                    reason=f"F1 score dropped from {baseline_f1:.3f} to {current_f1:.3f} ({drift*100:.1f}% drift)",
                    metadata={
                        "baseline_f1": baseline_f1,
                        "current_f1": current_f1,
                        "drift_percentage": round(drift * 100, 2),
                        "threshold": round(self.drift_threshold * 100, 2)
                    },
                    timestamp=datetime.now(),
                    should_retrain=True
                )
                
                logger.warning(f"Performance drift detected for {model_name}: {drift*100:.1f}% drop")
                return event
            
            logger.info(f"Performance check passed: drift {drift*100:.1f}% (threshold: {self.drift_threshold*100:.1f}%)")
            return None
        except Exception as e:
            logger.error(f"Performance drift check failed: {e}")
            return None
    
    async def check_statute_updates(self, model_name: str) -> Optional[TriggerEvent]:
        """Check for new statutes/legal updates that require model retraining"""
        try:
            logger.info(f"Checking for statute updates since last retraining")
            
            last_retrain = self.last_retraining.get(model_name, datetime.min)
            
            # Query statute updates from external sources
            # - Web scraping of legal databases
            # - API calls to statute update services
            # - Manual updates to statute registry
            statute_updates = []  # would fetch from external sources
            recent_updates = [s for s in statute_updates if s.get("date") > last_retrain]
            
            if recent_updates:
                event = TriggerEvent(
                    trigger_type=TriggerType.STATUTE_UPDATE,
                    model_name=model_name,
                    severity="high" if len(recent_updates) > 5 else "medium",
                    reason=f"{len(recent_updates)} new statutes/legal updates since last retraining",
                    metadata={
                        "updates_count": len(recent_updates),
                        "last_retraining": last_retrain.isoformat(),
                        "affected_jurisdictions": ["US Federal", "State Laws"]  # would extract
                    },
                    timestamp=datetime.now(),
                    should_retrain=True
                )
                
                logger.warning(f"Statute updates detected for {model_name}: {len(recent_updates)} updates")
                return event
            
            logger.info("No recent statute updates detected")
            return None
        except Exception as e:
            logger.error(f"Statute update check failed: {e}")
            return None
    
    async def check_scheduled_retraining(self, model_name: str) -> Optional[TriggerEvent]:
        """Check if model is due for scheduled retraining"""
        try:
            logger.info(f"Checking scheduled retraining for {model_name}")
            
            last_retrain = self.last_retraining.get(model_name, datetime.min)
            time_since_retrain = datetime.now() - last_retrain
            
            if time_since_retrain > self.retraining_interval:
                event = TriggerEvent(
                    trigger_type=TriggerType.SCHEDULED_RETRAIN,
                    model_name=model_name,
                    severity="low",
                    reason=f"Scheduled retraining interval ({self.retraining_interval.days} days) exceeded",
                    metadata={
                        "last_retraining": last_retrain.isoformat(),
                        "days_since": time_since_retrain.days,
                        "interval_days": self.retraining_interval.days
                    },
                    timestamp=datetime.now(),
                    should_retrain=True
                )
                
                logger.info(f"Scheduled retraining triggered for {model_name}: {time_since_retrain.days} days since last retrain")
                return event
            
            logger.info(f"Scheduled check passed: {time_since_retrain.days} days (interval: {self.retraining_interval.days})")
            return None
        except Exception as e:
            logger.error(f"Scheduled retraining check failed: {e}")
            return None
    
    async def check_inference_errors(self, model_name: str) -> Optional[TriggerEvent]:
        """Check for increased inference errors"""
        try:
            logger.info(f"Checking inference error rate for {model_name}")
            
            # Query recent inference error counts
            # SELECT COUNT(*) FROM Inferences WHERE model_id = ? AND status = 'error' AND created_at > now() - interval 24 hour
            error_count_24h = 0  # would query DB
            total_inferences_24h = 100  # would query DB
            
            if total_inferences_24h > 0:
                error_rate = error_count_24h / total_inferences_24h
                
                if error_rate > 0.05:  # 5% error rate threshold
                    event = TriggerEvent(
                        trigger_type=TriggerType.INFERENCE_ERROR,
                        model_name=model_name,
                        severity="high" if error_rate > 0.10 else "medium",
                        reason=f"Inference error rate {error_rate*100:.1f}% in last 24h ({error_count_24h}/{total_inferences_24h})",
                        metadata={
                            "error_count_24h": error_count_24h,
                            "total_inferences_24h": total_inferences_24h,
                            "error_rate": round(error_rate * 100, 2)
                        },
                        timestamp=datetime.now(),
                        should_retrain=True
                    )
                    
                    logger.warning(f"High inference error rate detected for {model_name}: {error_rate*100:.1f}%")
                    return event
            
            logger.info(f"Inference error check passed")
            return None
        except Exception as e:
            logger.error(f"Inference error check failed: {e}")
            return None
    
    async def evaluate_triggers(self, model_name: str) -> List[TriggerEvent]:
        """Evaluate all trigger conditions for a model"""
        logger.info(f"Evaluating all triggers for {model_name}")
        
        triggers = []
        
        # Check feedback threshold
        feedback_trigger = await self.check_feedback_threshold(model_name)
        if feedback_trigger:
            triggers.append(feedback_trigger)
        
        # Check performance drift
        drift_trigger = await self.check_performance_drift(model_name)
        if drift_trigger:
            triggers.append(drift_trigger)
        
        # Check statute updates
        statute_trigger = await self.check_statute_updates(model_name)
        if statute_trigger:
            triggers.append(statute_trigger)
        
        # Check scheduled retraining
        scheduled_trigger = await self.check_scheduled_retraining(model_name)
        if scheduled_trigger:
            triggers.append(scheduled_trigger)
        
        # Check inference errors
        error_trigger = await self.check_inference_errors(model_name)
        if error_trigger:
            triggers.append(error_trigger)
        
        logger.info(f"Trigger evaluation complete: {len(triggers)} triggers activated")
        return triggers
    
    async def process_triggers(self, triggers: List[TriggerEvent]) -> Dict[str, any]:
        """Process triggered events and queue retraining tasks"""
        logger.info(f"Processing {len(triggers)} trigger events")
        
        retraining_tasks = []
        
        for trigger in triggers:
            logger.info(f"Processing trigger: {trigger.trigger_type.value} for {trigger.model_name}")
            
            if trigger.should_retrain:
                # Queue retraining task
                task = {
                    "model_name": trigger.model_name,
                    "trigger_type": trigger.trigger_type.value,
                    "severity": trigger.severity,
                    "reason": trigger.reason,
                    "metadata": trigger.metadata,
                    "timestamp": trigger.timestamp.isoformat()
                }
                retraining_tasks.append(task)
                
                # Send to task queue if available
                if self.queue:
                    await self.queue.enqueue_task(
                        "retraining",
                        task_data=task,
                        priority="high" if trigger.severity in ["critical", "high"] else "normal"
                    )
                
                logger.warning(f"Retraining task queued for {trigger.model_name}: {trigger.reason}")
            
            # Execute callbacks
            for callback in self.trigger_callbacks:
                try:
                    await callback(trigger) if asyncio.iscoroutinefunction(callback) else callback(trigger)
                except Exception as e:
                    logger.error(f"Callback execution failed: {e}")
        
        return {
            "processed_triggers": len(triggers),
            "retraining_tasks_queued": len(retraining_tasks),
            "tasks": retraining_tasks
        }
    
    async def run_monitor(self, models: List[str], check_interval_minutes: int = 60) -> None:
        """Continuously monitor models for retraining triggers"""
        logger.info(f"Starting trigger monitor for {len(models)} models (interval: {check_interval_minutes}m)")
        
        while True:
            try:
                for model_name in models:
                    triggers = await self.evaluate_triggers(model_name)
                    if triggers:
                        await self.process_triggers(triggers)
                
                logger.info(f"Monitor cycle complete. Next check in {check_interval_minutes} minutes")
                await asyncio.sleep(check_interval_minutes * 60)
            except Exception as e:
                logger.error(f"Monitor error: {e}")
                await asyncio.sleep(60)  # Retry after 1 minute
