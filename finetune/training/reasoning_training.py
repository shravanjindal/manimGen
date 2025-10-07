#!/usr/bin/env python3
"""
Manim Reasoning SFT Training Script - Single GPU
================================================

This script performs the second stage of training (reasoning SFT) where we fine-tune
a previously trained SFT adapter to learn reasoning steps before generating code.

This script loads a base model, applies a previously trained adapter, and continues
training with reasoning data.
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
from peft import LoraConfig, PeftModel, prepare_model_for_kbit_training
from trl import SFTTrainer, SFTConfig
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def setup_environment():
    """Set up environment variables for optimal CUDA memory usage."""
    os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
    logger.info("Environment configured for CUDA memory optimization")

def load_and_prepare_reasoning_dataset(data_path):
    """Load and format the reasoning training dataset."""
    logger.info(f"Loading reasoning dataset from {data_path}")
    dataset = load_dataset("parquet", data_files=data_path, split="train")
    
    def formatting_prompts_func(example):
        """
        Creates the prompt format with a reasoning step. The model will learn to 
        think step-by-step before generating the code.
        """
        if example['instruction'] and example['reasoning'] and example['code']:
            # Format: Instruction -> Reasoning -> Response
            text = (
                f"### Instruction:\n{example['instruction']}\n\n"
                f"### Reasoning:\n{example['reasoning']}\n\n"
                f"### Response:\n```python\n{example['code']}\n```"
            )
            return {"text": text}
        return {"text": ""}
    
    formatted_dataset = dataset.map(formatting_prompts_func).filter(lambda x: len(x['text']) > 0)
    columns_to_remove = [col for col in formatted_dataset.column_names if col != 'text']
    cleaned_dataset = formatted_dataset.remove_columns(columns_to_remove)
    
    logger.info(f"Reasoning dataset prepared with {len(cleaned_dataset)} rows")
    return cleaned_dataset

def setup_model_with_adapter(model_id, adapter_path, use_fp16=True):
    """Set up the model by loading base model and applying the SFT adapter."""
    logger.info(f"Loading base model: {model_id}")
    
    # Configure quantization
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16 if use_fp16 else torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    
    # Load base model with quantization
    base_model = AutoModelForCausalLM.from_pretrained(
        model_id,
        quantization_config=bnb_config,
        device_map="auto",
        torch_dtype=torch.float16 if use_fp16 else torch.bfloat16,
    )
    
    # Load tokenizer
    tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    
    # Prepare the model for k-bit training to enable gradient checkpointing
    logger.info("Preparing model for K-bit training...")
    base_model = prepare_model_for_kbit_training(base_model, use_gradient_checkpointing=True)
    
    # Load the LoRA adapter and apply it to the prepared base model
    logger.info(f"Loading adapter from {adapter_path} and applying it to the base model...")
    model = PeftModel.from_pretrained(base_model, adapter_path, is_trainable=True)
    logger.info("Adapter loaded successfully in trainable mode.")
    
    # Print trainable parameters info
    model.print_trainable_parameters()
    
    return model, tokenizer

def create_lora_config():
    """Create LoRA configuration (for reference, adapter already loaded)."""
    return LoraConfig(
        r=16,
        lora_alpha=32,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
    )

def create_reasoning_training_config(output_dir, batch_size=1, accumulation_steps=8, 
                                   epochs=3, learning_rate=2e-4, use_fp16=True):
    """Create SFT training configuration optimized for reasoning training."""
    return SFTConfig(
        output_dir=output_dir,
        
        # Memory optimization settings
        per_device_train_batch_size=batch_size,
        gradient_accumulation_steps=accumulation_steps,
        fp16=use_fp16,
        
        # Enhanced gradient checkpointing for reasoning training
        gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        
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
    parser = argparse.ArgumentParser(description="Manim Reasoning SFT Training")
    parser.add_argument("--data_path", type=str, required=True,
                        help="Path to the reasoning training dataset (parquet file)")
    parser.add_argument("--adapter_path", type=str, required=True,
                        help="Path to the previously trained SFT adapter")
    parser.add_argument("--model_id", type=str, 
                        default="Qwen/Qwen2.5-Coder-7B-Instruct",
                        help="Base model identifier from HuggingFace")
    parser.add_argument("--output_dir", type=str, 
                        default="qwen2.5-coder-7b-manim-reasoning-sft",
                        help="Output directory for the reasoning-trained model")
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
    
    # Load reasoning dataset
    dataset = load_and_prepare_reasoning_dataset(args.data_path)
    
    # Setup model with adapter and tokenizer
    model, tokenizer = setup_model_with_adapter(args.model_id, args.adapter_path, args.use_fp16)
    
    # Create training configuration
    sft_config = create_reasoning_training_config(
        args.output_dir, 
        args.batch_size, 
        args.accumulation_steps,
        args.epochs, 
        args.learning_rate, 
        args.use_fp16
    )
    
    # Create trainer (no need for peft_config since adapter is already applied)
    trainer = SFTTrainer(
        model=model,
        args=sft_config,
        train_dataset=dataset,
    )
    
    # Start reasoning training
    logger.info("Starting reasoning SFT training...")
    trainer.train()
    logger.info("Reasoning training completed!")
    
    # Save the model
    trainer.save_model()
    logger.info(f"Reasoning model saved to {args.output_dir}")

if __name__ == "__main__":
    main() 