#!/usr/bin/env python3
"""
Fixed Multi-GPU Manim Fine-tuning Script
Handles device placement issues and provides single-GPU fallback
"""

import os
import gc
import time
import torch
import warnings
from datetime import datetime
from datasets import load_dataset
from transformers import (
    AutoTokenizer, AutoModelForCausalLM, TrainingArguments,
    BitsAndBytesConfig, DataCollatorForLanguageModeling
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from trl import SFTTrainer, SFTConfig
import accelerate
from accelerate import Accelerator

# Suppress warnings
warnings.filterwarnings("ignore")
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["WANDB_DISABLED"] = "true"

def setup_environment():
    """Setup training environment with proper device handling"""
    print("🔧 Setting up training environment...")
    
    # Check GPU availability
    if not torch.cuda.is_available():
        raise RuntimeError("❌ CUDA not available!")
    
    gpu_count = torch.cuda.device_count()
    print(f"🎯 Found {gpu_count} GPU(s)")
    
    for i in range(gpu_count):
        props = torch.cuda.get_device_properties(i)
        memory_gb = props.total_memory / (1024**3)
        print(f"  GPU {i}: {props.name} - {memory_gb:.1f}GB")
    
    # Clear GPU memory
    torch.cuda.empty_cache()
    gc.collect()
    
    return gpu_count

def load_model_and_tokenizer(use_multi_gpu=True):
    """Load model and tokenizer with proper device mapping"""
    model_name = "Qwen/Qwen2.5-Coder-7B-Instruct"
    print(f"📦 Loading model: {model_name}")
    
    # Setup quantization
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=False,
    )
    
    # Load tokenizer
    print("📝 Loading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(
        model_name,
        trust_remote_code=True,
        padding_side="right"
    )
    
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    
    # Determine device map strategy
    device_map = None
    if use_multi_gpu and torch.cuda.device_count() > 1:
        print("🎯 Using multi-GPU setup")
        device_map = "auto"
    else:
        print("🎯 Using single-GPU setup")
        device_map = {"": 0}  # Force everything to GPU 0
    
    print(f"🔧 Device map: {device_map}")
    
    # Load model
    print("🤖 Loading model...")
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        quantization_config=bnb_config,
        device_map=device_map,
        trust_remote_code=True,
        torch_dtype=torch.bfloat16,
        low_cpu_mem_usage=True,
        attn_implementation="eager"  # More stable than flash attention
    )
    
    return model, tokenizer

def setup_lora_and_training(model, tokenizer, multi_gpu=True):
    """Setup LoRA configuration and training parameters"""
    print("🔧 Setting up LoRA configuration...")
    
    # Prepare model for training
    model = prepare_model_for_kbit_training(model)
    
    # LoRA configuration - adjusted for multi-GPU
    lora_config = LoraConfig(
        r=32 if multi_gpu else 16,  # Higher rank for multi-GPU
        lora_alpha=64 if multi_gpu else 32,
        target_modules=[
            "q_proj", "k_proj", "v_proj", "o_proj",
            "gate_proj", "up_proj", "down_proj"
        ],
        lora_dropout=0.1,
        bias="none",
        task_type="CAUSAL_LM"
    )
    
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()
    
    return model

def load_and_prepare_dataset(tokenizer, max_seq_length=8192):
    """Load and prepare training dataset"""
    print("📚 Loading dataset...")
    
    try:
        dataset = load_dataset("thanhkt/manim_code", split="train")
        print(f"📊 Dataset loaded: {len(dataset)} examples")
    except Exception as e:
        print(f"❌ Failed to load dataset: {e}")
        # Fallback to a smaller sample
        dataset = load_dataset("thanhkt/manim_code", split="train[:100]")
        print(f"📊 Using sample dataset: {len(dataset)} examples")
    
    def format_prompt(example):
        return f"### Instruction:\n{example['instruction']}\n\n### Response:\n{example['output']}<|endoftext|>"
    
    def tokenize_function(examples):
        texts = [format_prompt(ex) for ex in examples]
        tokenized = tokenizer(
            texts,
            truncation=True,
            padding=False,
            max_length=max_seq_length,
            return_tensors=None
        )
        return tokenized
    
    # Process dataset
    dataset = dataset.map(
        lambda x: {"text": format_prompt(x)},
        remove_columns=dataset.column_names
    )
    
    tokenized_dataset = dataset.map(
        lambda x: tokenizer(
            x["text"],
            truncation=True,
            padding=False,
            max_length=max_seq_length,
            return_tensors=None
        ),
        remove_columns=["text"],
        batched=True
    )
    
    return tokenized_dataset

class SafeTrainingMonitor:
    """Enhanced training monitor with device safety checks"""
    def __init__(self):
        self.step_count = 0
        self.start_time = time.time()
    
    def log_step(self, logs=None):
        self.step_count += 1
        
        # Check GPU memory
        if torch.cuda.is_available():
            gpu_info = []
            for i in range(torch.cuda.device_count()):
                allocated = torch.cuda.memory_allocated(i) / (1024**3)
                reserved = torch.cuda.memory_reserved(i) / (1024**3)
                gpu_info.append(f"GPU {i}: {allocated:.2f}GB/{reserved:.2f}GB")
            
            print(f"📊 Step {self.step_count} - {', '.join(gpu_info)}")
        
        # Log training metrics
        if logs:
            loss = logs.get('train_loss', 'N/A')
            lr = logs.get('learning_rate', 'N/A')
            print(f"📈 Loss: {loss}, LR: {lr}")

def create_safe_trainer(model, tokenizer, train_dataset, multi_gpu=True):
    """Create trainer with proper device handling"""
    print("🎯 Setting up trainer...")
    
    # Training arguments
    max_seq_length = 8192 if multi_gpu else 4096
    per_device_batch_size = 2 if multi_gpu else 1
    gradient_accumulation_steps = 2 if multi_gpu else 4
    
    # Use SFTConfig instead of TrainingArguments for TRL
    training_args = SFTConfig(
        output_dir="./manim-qwen-lora",
        num_train_epochs=1,
        per_device_train_batch_size=per_device_batch_size,
        gradient_accumulation_steps=gradient_accumulation_steps,
        warmup_steps=50,
        learning_rate=2e-4,
        fp16=False,
        bf16=True,
        logging_steps=10,
        save_steps=100,
        save_total_limit=2,
        remove_unused_columns=False,
        dataloader_drop_last=True,
        gradient_checkpointing=True,
        max_seq_length=max_seq_length,
        packing=multi_gpu,  # Enable packing for multi-GPU
        dataset_text_field="text",  # Moved to SFTConfig
        # Device and distributed settings
        dataloader_pin_memory=False,  # Reduces memory pressure
        dataloader_num_workers=0,     # Avoid multiprocessing issues
    )
    
    # Data collator
    data_collator = DataCollatorForLanguageModeling(
        tokenizer=tokenizer,
        mlm=False,
        pad_to_multiple_of=8
    )
    
    # Custom trainer with device safety
    class SafeSFTTrainer(SFTTrainer):
        def __init__(self, *args, **kwargs):
            self.monitor = SafeTrainingMonitor()
            super().__init__(*args, **kwargs)
        
        def training_step(self, model, inputs, num_items_in_batch=None):
            """Override training step with device safety"""
            try:
                # Ensure all inputs are on the same device as model
                if hasattr(model, 'device'):
                    target_device = model.device
                elif hasattr(model, 'module') and hasattr(model.module, 'device'):
                    target_device = model.module.device
                else:
                    target_device = next(model.parameters()).device
                
                # Move inputs to target device
                for key in inputs:
                    if isinstance(inputs[key], torch.Tensor):
                        inputs[key] = inputs[key].to(target_device)
                
                return super().training_step(model, inputs, num_items_in_batch)
            except Exception as e:
                print(f"❌ Training step failed: {e}")
                raise
        
        def log(self, logs):
            self.monitor.log_step(logs)
            super().log(logs)
    
    # Create trainer
    trainer = SafeSFTTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        tokenizer=tokenizer,
        data_collator=data_collator,
    )
    
    return trainer

def main():
    """Main training function with fallback logic"""
    print("🚀 Starting Manim Fine-tuning with Device Safety")
    print(f"⏰ Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # Setup environment
        gpu_count = setup_environment()
        multi_gpu = gpu_count > 1
        
        # Try multi-GPU first, fallback to single GPU
        for attempt, use_multi_gpu in enumerate([multi_gpu, False], 1):
            if attempt > 1:
                print("\n🔄 Falling back to single-GPU mode...")
                torch.cuda.empty_cache()
                gc.collect()
            
            try:
                print(f"\n📋 Attempt {attempt}: {'Multi-GPU' if use_multi_gpu else 'Single-GPU'}")
                
                # Load model and tokenizer
                model, tokenizer = load_model_and_tokenizer(use_multi_gpu)
                
                # Setup LoRA
                model = setup_lora_and_training(model, tokenizer, use_multi_gpu)
                
                # Load dataset
                max_seq_length = 8192 if use_multi_gpu else 4096
                train_dataset = load_and_prepare_dataset(tokenizer, max_seq_length)
                
                # Create trainer
                trainer = create_safe_trainer(model, tokenizer, train_dataset, use_multi_gpu)
                
                # Print GPU state before training
                print("\n📊 GPU state before training:")
                for i in range(torch.cuda.device_count()):
                    allocated = torch.cuda.memory_allocated(i) / (1024**3)
                    reserved = torch.cuda.memory_reserved(i) / (1024**3)
                    print(f"  GPU {i}: {allocated:.2f}GB allocated, {reserved:.2f}GB reserved")
                
                # Start training
                print("\n🚀 Starting training...")
                start_time = time.time()
                
                trainer.train()
                
                end_time = time.time()
                training_time = end_time - start_time
                
                print(f"\n✅ Training completed successfully!")
                print(f"⏱️  Training time: {training_time/60:.1f} minutes")
                
                # Save model
                trainer.save_model("./manim-qwen-lora-final")
                print("💾 Model saved to ./manim-qwen-lora-final")
                
                return  # Success, exit the retry loop
                
            except RuntimeError as e:
                if "device" in str(e).lower() and use_multi_gpu:
                    print(f"❌ Multi-GPU attempt failed: {e}")
                    print("🔄 Will try single-GPU mode...")
                    continue
                else:
                    raise
            
        print("❌ Both multi-GPU and single-GPU attempts failed!")
        
    except Exception as e:
        print(f"❌ Training failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Cleanup
        print("\n🧹 Cleaning up...")
        torch.cuda.empty_cache()
        gc.collect()

if __name__ == "__main__":
    main() 