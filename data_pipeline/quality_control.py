"""Quality control for training data"""

import logging
from typing import List, Dict, Tuple
import json

logger = logging.getLogger(__name__)

class QualityControlEngine:
    """QC for training data"""
    
    def __init__(self, threshold: float = 0.7):
        self.threshold = threshold
    
    def check_citation_validity(self, response: str, citations: List[str]) -> Tuple[bool, float]:
        """Verify citations"""
        valid_count = sum(1 for c in citations if c.lower() in response.lower())
        score = valid_count / len(citations) if citations else 1.0
        return score >= self.threshold, score
    
    def check_coherence(self, text: str) -> Tuple[bool, float]:
        """Check text coherence"""
        try:
            sentences = text.split(".")
            valid = sum(1 for s in sentences if len(s.split()) >= 3)
            score = valid / len(sentences) if sentences else 0.0
            return score >= self.threshold, score
        except Exception as e:
            logger.error(f"Coherence check failed: {e}")
            return False, 0.0
    
    def run_qc(self, data_point: Dict) -> Tuple[bool, Dict]:
        """Run full QC pipeline"""
        scores = {}
        
        if "citations" in data_point:
            _, score = self.check_citation_validity(
                data_point.get("response", ""),
                data_point.get("citations", [])
            )
            scores["citations"] = score
        
        _, score = self.check_coherence(data_point.get("response", ""))
        scores["coherence"] = score
        
        overall = sum(scores.values()) / len(scores) if scores else 0.0
        is_valid = overall >= self.threshold
        
        return is_valid, {"scores": scores, "overall": overall}
