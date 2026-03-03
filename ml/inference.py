"""Inference wrapper - handles model loading, prediction, and batch inference"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from pathlib import Path
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

logger = logging.getLogger(__name__)

@dataclass
class InferenceRequest:
    """Single inference request"""
    prompt: str
    max_tokens: int = 512
    temperature: float = 0.7
    top_p: float = 0.95
    num_return_sequences: int = 1

@dataclass
class InferenceResponse:
    """Inference response"""
    prompt: str
    responses: List[str]
    model_version: str
    inference_time_ms: float
    tokens_generated: int

class InferenceWrapper:
    """Handles model inference and prediction"""
    
    def __init__(
        self,
        model_identifier: str,
        model_path: Optional[str] = None,
        device: str = "auto",
        dtype: str = "float16",
        load_in_8bit: bool = False,
        load_in_4bit: bool = False
    ):
        """
        Initialize inference wrapper
        
        Args:
            model_identifier: Model path or HuggingFace model ID
            model_path: Local path to fine-tuned model
            device: Device to load model on ("auto", "cuda", "cpu")
            dtype: Data type for model ("float32", "float16", "bfloat16")
            load_in_8bit: Load model in 8-bit quantization
            load_in_4bit: Load model in 4-bit quantization
        """
        self.model_identifier = model_identifier
        self.model_path = model_path or model_identifier
        self.device = device
        self.dtype = self._get_dtype(dtype)
        self.load_in_8bit = load_in_8bit
        self.load_in_4bit = load_in_4bit
        
        self.model = None
        self.tokenizer = None
        self.model_version = None
    
    def _get_dtype(self, dtype_str: str) -> torch.dtype:
        """Convert dtype string to torch dtype"""
        dtype_map = {
            "float32": torch.float32,
            "float16": torch.float16,
            "bfloat16": torch.bfloat16,
        }
        return dtype_map.get(dtype_str, torch.float16)
    
    def load_model(self) -> bool:
        """Load model and tokenizer"""
        try:
            logger.info(f"Loading model: {self.model_path}")
            
            # Load tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_path)
            if not self.tokenizer.pad_token:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            
            # Load model with appropriate settings
            model_kwargs = {
                "device_map": self.device,
                "torch_dtype": self.dtype,
            }
            
            if self.load_in_8bit:
                model_kwargs["load_in_8bit"] = True
            elif self.load_in_4bit:
                model_kwargs["load_in_4bit"] = True
            
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_path,
                **model_kwargs
            )
            
            # Set model to evaluation mode
            self.model.eval()
            
            logger.info(f"Model loaded successfully")
            
            # Extract version from model path
            path_obj = Path(self.model_path)
            self.model_version = path_obj.name
            
            return True
        except Exception as e:
            logger.error(f"Model loading failed: {e}")
            return False
    
    def unload_model(self) -> None:
        """Unload model and clear memory"""
        try:
            if self.model is not None:
                self.model.to("cpu")
                del self.model
                self.model = None
            
            if self.tokenizer is not None:
                del self.tokenizer
                self.tokenizer = None
            
            torch.cuda.empty_cache()
            logger.info("Model unloaded")
        except Exception as e:
            logger.error(f"Model unloading failed: {e}")
    
    async def predict(self, request: InferenceRequest) -> Optional[InferenceResponse]:
        """Run single prediction"""
        try:
            if self.model is None or self.tokenizer is None:
                logger.error("Model not loaded")
                return None
            
            import time
            start_time = time.time()
            
            # Tokenize input
            inputs = self.tokenizer(
                request.prompt,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=2048
            ).to(self.model.device)
            
            # Generate output
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=request.max_tokens,
                    temperature=request.temperature,
                    top_p=request.top_p,
                    num_return_sequences=request.num_return_sequences,
                    do_sample=True,
                    pad_token_id=self.tokenizer.pad_token_id,
                    eos_token_id=self.tokenizer.eos_token_id,
                )
            
            # Decode responses
            responses = []
            for output in outputs:
                response_text = self.tokenizer.decode(output, skip_special_tokens=True)
                # Remove the prompt from response
                response_text = response_text.replace(request.prompt, "", 1).strip()
                responses.append(response_text)
            
            inference_time = (time.time() - start_time) * 1000  # ms
            total_tokens = sum(len(output) for output in outputs)
            
            logger.info(f"Inference completed: {len(responses)} responses in {inference_time:.0f}ms")
            
            return InferenceResponse(
                prompt=request.prompt,
                responses=responses,
                model_version=self.model_version,
                inference_time_ms=inference_time,
                tokens_generated=total_tokens
            )
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            return None
    
    async def batch_predict(
        self,
        prompts: List[str],
        max_tokens: int = 512,
        temperature: float = 0.7
    ) -> List[InferenceResponse]:
        """Run batch predictions"""
        logger.info(f"Starting batch prediction for {len(prompts)} prompts")
        
        responses = []
        for i, prompt in enumerate(prompts):
            request = InferenceRequest(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature
            )
            response = await self.predict(request)
            if response:
                responses.append(response)
            
            if (i + 1) % 10 == 0:
                logger.info(f"Batch progress: {i + 1}/{len(prompts)}")
        
        logger.info(f"Batch prediction complete: {len(responses)}/{len(prompts)} successful")
        return responses
    
    async def stream_prediction(self, request: InferenceRequest):
        """Stream prediction tokens as they're generated"""
        try:
            if self.model is None or self.tokenizer is None:
                logger.error("Model not loaded")
                return
            
            # Tokenize input
            inputs = self.tokenizer(
                request.prompt,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=2048
            ).to(self.model.device)
            
            # For actual streaming, would need TextIteratorStreamer
            # This is a simplified version
            with torch.no_grad():
                for _ in range(request.max_tokens):
                    outputs = self.model.generate(
                        **inputs,
                        max_new_tokens=1,
                        do_sample=True,
                        temperature=request.temperature,
                        top_p=request.top_p,
                        pad_token_id=self.tokenizer.pad_token_id,
                    )
                    
                    token_logits = outputs[0, -1, :]
                    next_token_id = torch.argmax(token_logits, dim=-1).unsqueeze(0)
                    token_text = self.tokenizer.decode(next_token_id[0], skip_special_tokens=True)
                    
                    yield token_text
                    
                    inputs = outputs
        except Exception as e:
            logger.error(f"Stream prediction failed: {e}")
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information"""
        if self.model is None:
            return {"loaded": False}
        
        return {
            "loaded": True,
            "model_identifier": self.model_identifier,
            "model_version": self.model_version,
            "model_dtype": str(self.dtype),
            "device": str(self.model.device),
            "total_parameters": sum(p.numel() for p in self.model.parameters()),
            "trainable_parameters": sum(p.numel() for p in self.model.parameters() if p.requires_grad),
        }
    
    async def health_check(self) -> bool:
        """Verify model can run inference"""
        try:
            test_request = InferenceRequest(
                prompt="Test prompt",
                max_tokens=10
            )
            response = await self.predict(test_request)
            return response is not None
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False
