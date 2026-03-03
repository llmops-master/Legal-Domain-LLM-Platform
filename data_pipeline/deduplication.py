"""Deduplication logic for datasets"""

import logging
import hashlib
from typing import List, Dict

logger = logging.getLogger(__name__)

class DeduplicationEngine:
    """Remove duplicate and near-duplicate data"""
    
    def __init__(self, similarity_threshold: float = 0.95):
        self.similarity_threshold = similarity_threshold
    
    def hash_text(self, text: str) -> str:
        """Create hash of text"""
        return hashlib.sha256(text.encode()).hexdigest()
    
    def exact_deduplication(self, data_points: List[Dict]) -> List[Dict]:
        """Remove exact duplicates"""
        unique_points = []
        seen = set()
        
        for point in data_points:
            content_hash = self.hash_text(point.get("response", "") + point.get("instruction", ""))
            if content_hash not in seen:
                seen.add(content_hash)
                unique_points.append(point)
        
        logger.info(f"Exact dedup: {len(data_points)} -> {len(unique_points)}")
        return unique_points
    
    def deduplicate(self, data_points: List[Dict]) -> List[Dict]:
        """Run deduplication pipeline"""
        return self.exact_deduplication(data_points)
