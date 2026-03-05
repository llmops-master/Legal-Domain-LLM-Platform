"""QLoRA fine-tuning pipeline for LLMs"""

import logging
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass, field
import json

logger = logging.getLogger(__name__)

@dataclass
class LoRAConfig:
    """LoRA configuration"""
    r: int = 8  # LoRA rank
    lora_alpha: int = 16  # LoRA scaling
    lora_dropout: float = 0.05
    bias: str = "none"
    task_type: str = "CAUSAL_LM"
    target_modules: list = field(default_factory=lambda: ["q_proj", "v_proj", "k_proj", "o_proj"])

@dataclass
class QLoRAConfig:
    """QLoRA (Quantization + LoRA) configuration"""
    # Quantization settings
    load_in_4bit: bool = True
    bnb_4bit_use_double_quant: bool = True
    bnb_4bit_quant_type: str = "nf4"
    bnb_4bit_compute_dtype: str = "float16"
    
    # LoRA settings
    lora_config: LoRAConfig = field(default_factory=LoRAConfig)
    
    # Training settings
    output_dir: str = "./checkpoints"
    num_train_epochs: int = 3
    per_device_train_batch_size: int = 4
    per_device_eval_batch_size: int = 4
    gradient_accumulation_steps: int = 4
    warmup_steps: int = 100
    weight_decay: float = 0.01
    learning_rate: float = 2e-4
    bf16: bool = True
    tf32: bool = True
    
    # Evaluation settings
    eval_strategy: str = "steps"
    eval_steps: int = 100
    save_strategy: str = "steps"
    save_steps: int = 100
    save_total_limit: int = 3
    
    # Data settings
    max_seq_length: int = 512
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "load_in_4bit": self.load_in_4bit,
            "bnb_4bit_use_double_quant": self.bnb_4bit_use_double_quant,
            "bnb_4bit_quant_type": self.bnb_4bit_quant_type,
            "bnb_4bit_compute_dtype": self.bnb_4bit_compute_dtype,
            "output_dir": self.output_dir,
            "num_train_epochs": self.num_train_epochs,
            "per_device_train_batch_size": self.per_device_train_batch_size,
            "per_device_eval_batch_size": self.per_device_eval_batch_size,
            "gradient_accumulation_steps": self.gradient_accumulation_steps,
            "warmup_steps": self.warmup_steps,
            "learning_rate": self.learning_rate,
            "max_seq_length": self.max_seq_length,
        }

class QLoRATrainer:
    """QLoRA fine-tuning trainer"""
    
    def __init__(self, config: QLoRAConfig):
        self.config = config
        self.model = None
        self.tokenizer = None
        self.trainer = None
    
    def prepare_quantization(self) -> Dict[str, Any]:
        """Prepare quantization configuration"""
        from transformers import BitsAndBytesConfig
        import torch
        
        compute_dtype = getattr(torch, self.config.bnb_4bit_compute_dtype)
        
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=self.config.load_in_4bit,
            bnb_4bit_quant_type=self.config.bnb_4bit_quant_type,
            bnb_4bit_compute_dtype=compute_dtype,
            bnb_4bit_use_double_quant=self.config.bnb_4bit_use_double_quant,
        )
        
        logger.info("Quantization config prepared: nf4 quantization + double quant")
        return bnb_config
    
    def prepare_lora_config(self) -> Any:
        """Prepare LoRA configuration"""
        from peft import LoraConfig
        
        lora_config = LoraConfig(
            r=self.config.lora_config.r,
            lora_alpha=self.config.lora_config.lora_alpha,
            lora_dropout=self.config.lora_config.lora_dropout,
            bias=self.config.lora_config.bias,
            task_type=self.config.lora_config.task_type,
            target_modules=self.config.lora_config.target_modules,
        )
        
        logger.info(f"LoRA config prepared: rank={self.config.lora_config.r}, alpha={self.config.lora_config.lora_alpha}")
        return lora_config
    
    def load_model_for_training(self, model_id: str, token: Optional[str] = None) -> bool:
        """Load model with quantization and LoRA"""
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            from peft import get_peft_model
            
            logger.info(f"Loading {model_id} for QLoRA training...")
            
            # Prepare configs
            bnb_config = self.prepare_quantization()
            lora_config = self.prepare_lora_config()
            
            # Load model with quantization
            self.model = AutoModelForCausalLM.from_pretrained(
                model_id,
                quantization_config=bnb_config,
                device_map="auto",
                token=token,
            )
            
            # Apply LoRA
            self.model = get_peft_model(self.model, lora_config)
            
            # Load tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(model_id, token=token)
            self.tokenizer.pad_token = self.tokenizer.eos_token
            
            logger.info(f"Model loaded successfully with QLoRA")
            return True
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False
    
    def prepare_training_data(self, dataset: Any, train_tokenize_func: Callable) -> Dict[str, Any]:
        """Prepare and tokenize dataset"""
        try:
            # Tokenize dataset
            tokenized_dataset = dataset.map(
                train_tokenize_func,
                batched=True,
                remove_columns=dataset["train"].column_names,
            )
            
            logger.info(f"Dataset tokenized. Train: {len(tokenized_dataset['train'])}, Valid: {len(tokenized_dataset['eval'])}")
            return tokenized_dataset
        except Exception as e:
            logger.error(f"Dataset preparation failed: {e}")
            return {}
    
    def train(self, train_dataset: Any, eval_dataset: Optional[Any] = None) -> bool:
        """Run fine-tuning training"""
        try:
            from transformers import TrainingArguments, Trainer
            
            logger.info("Starting QLoRA fine-tuning...")
            
            # Training arguments
            training_args = TrainingArguments(
                output_dir=self.config.output_dir,
                num_train_epochs=self.config.num_train_epochs,
                per_device_train_batch_size=self.config.per_device_train_batch_size,
                per_device_eval_batch_size=self.config.per_device_eval_batch_size,
                gradient_accumulation_steps=self.config.gradient_accumulation_steps,
                warmup_steps=self.config.warmup_steps,
                learning_rate=self.config.learning_rate,
                weight_decay=self.config.weight_decay,
                bf16=self.config.bf16,
                tf32=self.config.tf32,
                logging_steps=10,
                eval_strategy=self.config.eval_strategy,
                eval_steps=self.config.eval_steps,
                save_strategy=self.config.save_strategy,
                save_steps=self.config.save_steps,
                save_total_limit=self.config.save_total_limit,
                report_to=["tensorboard"],
            )
            
            # Trainer
            self.trainer = Trainer(
                model=self.model,
                args=training_args,
                train_dataset=train_dataset,
                eval_dataset=eval_dataset,
                data_collator=self._create_data_collator(),
            )
            
            # Train
            self.trainer.train()
            
            logger.info("Fine-tuning completed successfully")
            return True
        except Exception as e:
            logger.error(f"Training failed: {e}")
            return False
    
    def _create_data_collator(self) -> Any:
        """Create data collator for batching"""
        from transformers import DataCollatorForSeq2Seq
        
        return DataCollatorForSeq2Seq(
            self.tokenizer,
            model=self.model,
            pad_to_multiple_of=8,
        )
    
    def save_model(self, save_path: str) -> bool:
        """Save fine-tuned model"""
        try:
            if self.model:
                self.model.save_pretrained(save_path)
                self.tokenizer.save_pretrained(save_path)
                logger.info(f"Model saved to {save_path}")
                return True
            return False
        except Exception as e:
            logger.error(f"Save failed: {e}")
            return False
