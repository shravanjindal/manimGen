#!/usr/bin/env python3
"""
Manim SFT Training Script - Single GPU
======================================

This script performs Supervised Fine-Tuning (SFT) of Qwen2.5-Coder-7B-Instruct 
for Manim animation code generation using LoRA and 4-bit quantization.

Optimized for single GPU training with memory constraints (tested on P100 16GB).
"""

import os
import argparse
import torch
from datasets import load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
)
from peft import LoraConfig
from trl import SFTTrainer, SFTConfig
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def setup_environment():
    """Set up environment variables for optimal CUDA memory usage."""
    os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
    logger.info("Environment configured for CUDA memory optimization")

def load_and_prepare_dataset(data_path):
    """Load and format the training dataset."""
    logger.info(f"Loading dataset from {data_path}")
    dataset = load_dataset("parquet", data_files=data_path, split="train")
    
    def formatting_prompts_func(example):
        if example['instruction'] and example['code']:
            text = f"### Instruction:\n{example['instruction']}\n\n### Response:\n```python\n{example['code']}\n```"
            return {"text": text}
        return {"text": ""}
    
    formatted_dataset = dataset.map(formatting_prompts_func).filter(lambda x: len(x['text']) > 0)
    columns_to_remove = [col for col in formatted_dataset.column_names if col != 'text']
    cleaned_dataset = formatted_dataset.remove_columns(columns_to_remove)
    
    logger.info(f"Dataset prepared with {len(cleaned_dataset)} rows")
    return cleaned_dataset

def setup_model_and_tokenizer(model_id, use_fp16=True):
    """Set up the model and tokenizer with quantization."""
    logger.info(f"Loading model: {model_id}")
    
    # Configure quantization
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16 if use_fp16 else torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    
    # Load model
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        quantization_config=bnb_config,
        device_map="auto",
        torch_dtype=torch.float16 if use_fp16 else torch.bfloat16,
    )
    
    # Load tokenizer
    tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    
    logger.info("Model and tokenizer loaded successfully")
    return model, tokenizer

def create_lora_config():
    """Create LoRA configuration."""
    return LoraConfig(
        r=16, 
        lora_alpha=32,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        lora_dropout=0.05, 
        bias="none", 
        task_type="CAUSAL_LM",
    )

def create_training_config(output_dir, batch_size=1, accumulation_steps=8, 
                          epochs=3, learning_rate=2e-4, use_fp16=True):
    """Create SFT training configuration."""
    return SFTConfig(
        output_dir=output_dir,
        
        # Memory optimization settings
        per_device_train_batch_size=batch_size,
        gradient_accumulation_steps=accumulation_steps,
        gradient_checkpointing=True,
        fp16=use_fp16,
        
        # Training parameters
        num_train_epochs=epochs,
        max_seq_length=2048,
        completion_only_loss=False, 
        packing=True,
        dataset_text_field="text",
        
        # Optimizer settings
        optim="paged_adamw_8bit", 
        learning_rate=learning_rate, 
        weight_decay=0.001,
        max_grad_norm=0.3, 
        warmup_ratio=0.03, 
        lr_scheduler_type="constant",
        
        # Logging and saving
        logging_steps=10,
        save_steps=50,
        push_to_hub=False,
        report_to="none",
    )

def main():
    parser = argparse.ArgumentParser(description="Manim SFT Training")
    parser.add_argument("--data_path", type=str, required=True,
                        help="Path to the training dataset (parquet file)")
    parser.add_argument("--model_id", type=str, 
                        default="Qwen/Qwen2.5-Coder-7B-Instruct",
                        help="Model identifier from HuggingFace")
    parser.add_argument("--output_dir", type=str, 
                        default="qwen2.5-coder-7b-manim-sft",
                        help="Output directory for the trained model")
    parser.add_argument("--batch_size", type=int, default=1,
                        help="Per device train batch size")
    parser.add_argument("--accumulation_steps", type=int, default=8,
                        help="Gradient accumulation steps")
    parser.add_argument("--epochs", type=int, default=3,
                        help="Number of training epochs")
    parser.add_argument("--learning_rate", type=float, default=2e-4,
                        help="Learning rate")
    parser.add_argument("--use_fp16", action="store_true", default=True,
                        help="Use FP16 precision (recommended for P100)")
    
    args = parser.parse_args()
    
    # Setup
    setup_environment()
    
    # Load dataset
    dataset = load_and_prepare_dataset(args.data_path)
    
    # Setup model and tokenizer
    model, tokenizer = setup_model_and_tokenizer(args.model_id, args.use_fp16)
    
    # Create configurations
    lora_config = create_lora_config()
    sft_config = create_training_config(
        args.output_dir, 
        args.batch_size, 
        args.accumulation_steps,
        args.epochs, 
        args.learning_rate, 
        args.use_fp16
    )
    
    # Create trainer
    trainer = SFTTrainer(
        model=model,
        args=sft_config,
        train_dataset=dataset,
        peft_config=lora_config,
    )
    
    # Start training
    logger.info("Starting SFT training...")
    trainer.train()
    logger.info("Training completed!")
    
    # Save the model
    trainer.save_model()
    logger.info(f"Model saved to {args.output_dir}")

if __name__ == "__main__":
    main() 