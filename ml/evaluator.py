"""Evaluation framework with legal-domain benchmarks"""

import logging
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class EvaluationMetric(str, Enum):
    """Evaluation metrics"""
    EXACT_MATCH = "exact_match"
    F1 = "f1"
    BLEU = "bleu"
    ROUGE = "rouge"
    BERT_SCORE = "bert_score"

@dataclass
class BenchmarkResult:
    """Benchmark result"""
    metric: str
    score: float
    details: Dict[str, Any]

class LegalBenchmarkEvaluator:
    """Legal domain-specific evaluator"""
    
    def __init__(self, model, tokenizer):
        self.model = model
        self.tokenizer = tokenizer
        self.results = {}
    
    def evaluate_clause_extraction(self, test_data: List[Dict]) -> BenchmarkResult:
        """Evaluate clause extraction accuracy"""
        try:
            total = len(test_data)
            correct = 0
            
            for sample in test_data:
                predicted = self._generate_output(sample["input"])
                # Simple exact match for now
                if predicted.lower().strip() == sample["expected"].lower().strip():
                    correct += 1
            
            score = correct / total if total > 0 else 0.0
            
            return BenchmarkResult(
                metric="clause_extraction_f1",
                score=score,
                details={"correct": correct, "total": total}
            )
        except Exception as e:
            logger.error(f"Clause extraction eval failed: {e}")
            return BenchmarkResult(metric="clause_extraction_f1", score=0.0, details={})
    
    def evaluate_qa_accuracy(self, test_data: List[Dict]) -> BenchmarkResult:
        """Evaluate Q&A accuracy with semantic similarity"""
        try:
            from embeddings.utils import EmbeddingService
            
            embed_service = EmbeddingService()
            scores = []
            
            for sample in test_data:
                predicted = self._generate_output(sample["question"])
                # Semantic similarity
                similarity = embed_service.semantic_similarity(
                    predicted,
                    sample["expected_answer"]
                )
                scores.append(similarity)
            
            avg_score = sum(scores) / len(scores) if scores else 0.0
            
            return BenchmarkResult(
                metric="qa_accuracy",
                score=avg_score,
                details={"num_samples": len(scores), "scores": scores}
            )
        except Exception as e:
            logger.error(f"QA evaluation failed: {e}")
            return BenchmarkResult(metric="qa_accuracy", score=0.0, details={})
    
    def evaluate_hallucination_rate(self, test_data: List[Dict]) -> BenchmarkResult:
        """Detect and measure hallucinations"""
        try:
            from embeddings.utils import EmbeddingService
            
            embed_service = EmbeddingService()
            hallucination_count = 0
            
            for sample in test_data:
                output = self._generate_output(sample["input"])
                reference = sample["reference"]
                
                # Low similarity = likely hallucination
                similarity = embed_service.semantic_similarity(output, reference)
                if similarity < 0.5:
                    hallucination_count += 1
            
            hallucination_rate = hallucination_count / len(test_data) if test_data else 0.0
            
            return BenchmarkResult(
                metric="hallucination_rate",
                score=hallucination_rate,
                details={"hallucinations": hallucination_count, "total": len(test_data)}
            )
        except Exception as e:
            logger.error(f"Hallucination eval failed: {e}")
            return BenchmarkResult(metric="hallucination_rate", score=1.0, details={})
    
    def evaluate_jurisdiction_classification(self, test_data: List[Dict]) -> BenchmarkResult:
        """Evaluate jurisdiction awareness"""
        try:
            correct = 0
            
            for sample in test_data:
                output = self._generate_output(sample["input"])
                jurisdiction = sample["jurisdiction"]
                
                # Check if jurisdiction is mentioned correctly
                if jurisdiction.lower() in output.lower():
                    correct += 1
            
            score = correct / len(test_data) if test_data else 0.0
            
            return BenchmarkResult(
                metric="jurisdiction_classification",
                score=score,
                details={"correct": correct, "total": len(test_data)}
            )
        except Exception as e:
            logger.error(f"Jurisdiction eval failed: {e}")
            return BenchmarkResult(metric="jurisdiction_classification", score=0.0, details={})
    
    def run_full_evaluation(self, eval_dataset: Dict[str, List[Dict]]) -> Dict[str, BenchmarkResult]:
        """Run complete evaluation suite"""
        results = {}
        
        if "clause_extraction" in eval_dataset:
            results["clause_extraction"] = self.evaluate_clause_extraction(
                eval_dataset["clause_extraction"]
            )
        
        if "qa" in eval_dataset:
            results["qa"] = self.evaluate_qa_accuracy(eval_dataset["qa"])
        
        if "hallucination" in eval_dataset:
            results["hallucination"] = self.evaluate_hallucination_rate(
                eval_dataset["hallucination"]
            )
        
        if "jurisdiction" in eval_dataset:
            results["jurisdiction"] = self.evaluate_jurisdiction_classification(
                eval_dataset["jurisdiction"]
            )
        
        self.results = results
        return results
    
    def get_summary(self) -> Dict[str, float]:
        """Get summarized evaluation results"""
        return {
            metric: result.score
            for metric, result in self.results.items()
        }
    
    def print_report(self) -> None:
        """Print detailed evaluation report"""
        if not self.results:
            print("No evaluation results available")
            return
        
        print("\n" + "="*80)
        print("Legal Domain Model Evaluation Report".center(80))
        print("="*80)
        
        for metric, result in self.results.items():
            print(f"\n{metric.upper()}: {result.score:.4f}")
            for key, value in result.details.items():
                print(f"  {key}: {value}")
        
        # Overall score
        if self.results:
            overall = sum(r.score for r in self.results.values()) / len(self.results)
            print(f"\nOVERALL SCORE: {overall:.4f}")
        
        print("="*80 + "\n")
    
    def _generate_output(self, input_text: str, max_length: int = 512) -> str:
        """Generate model output"""
        try:
            import torch
            
            inputs = self.tokenizer(input_text, return_tensors="pt")
            outputs = self.model.generate(
                **inputs,
                max_length=max_length,
                temperature=0.7,
                top_p=0.9,
            )
            
            output_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            return output_text
        except Exception as e:
            logger.error(f"Generation failed: {e}")
            return ""
