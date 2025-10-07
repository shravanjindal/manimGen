#!/usr/bin/env python3
"""
Manim Fine-tuning with FSDP + QLoRA for 2x T4 GPUs
Based on latest FSDP-QLoRA best practices from Hugging Face and Answer.AI
"""

import os
import gc
import time
import torch
import warnings
import multiprocessing
from datetime import datetime
from datasets import load_dataset
from transformers import (
    AutoTokenizer, AutoModelForCausalLM, 
    BitsAndBytesConfig, set_seed
)
from peft import LoraConfig, prepare_model_for_kbit_training
from peft.utils.other import fsdp_auto_wrap_policy
from trl import SFTTrainer, SFTConfig
from accelerate import Accelerator

# Suppress warnings and setup environment
warnings.filterwarnings("ignore")
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["WANDB_DISABLED"] = "true"
os.environ["CUDA_LAUNCH_BLOCKING"] = "1"

# Enable FSDP
os.environ["ACCELERATE_USE_FSDP"] = "1"
os.environ["FSDP_CPU_RAM_EFFICIENT_LOADING"] = "1"

def setup_environment():
    """Setup training environment"""
    print("🔧 Setting up FSDP + QLoRA environment...")
    
    if not torch.cuda.is_available():
        raise RuntimeError("❌ CUDA not available!")
    
    gpu_count = torch.cuda.device_count()
    print(f"🎯 Found {gpu_count} GPU(s)")
    
    if gpu_count < 2:
        print("⚠️  Warning: Less than 2 GPUs detected. FSDP benefits are limited.")
    
    for i in range(gpu_count):
        props = torch.cuda.get_device_properties(i)
        memory_gb = props.total_memory / (1024**3)
        print(f"  GPU {i}: {props.name} - {memory_gb:.1f}GB")
    
    # Clear GPU memory
    torch.cuda.empty_cache()
    gc.collect()
    
    return gpu_count

def load_model_and_tokenizer():
    """Load model and tokenizer with FSDP-QLoRA configuration"""
    model_name = "Qwen/Qwen2.5-Coder-7B-Instruct"
    print(f"📦 Loading model: {model_name}")
    
    # Initialize accelerator for FSDP
    accelerator = Accelerator()
    set_seed(1234)
    
    # Determine compute dtype and attention implementation
    if torch.cuda.is_bf16_supported():
        compute_dtype = torch.bfloat16
        attn_implementation = 'eager'  # More stable than flash_attention_2
        print("✅ Using BF16 precision")
    else:
        compute_dtype = torch.float16
        attn_implementation = 'sdpa'
        print("✅ Using FP16 precision")
    
    # Setup quantization config for FSDP compatibility
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=compute_dtype,
        bnb_4bit_use_double_quant=True,
        bnb_4bit_quant_storage=compute_dtype,  # CRITICAL for FSDP compatibility
    )
    
    # Load tokenizer
    print("📝 Loading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(
        model_name,
        trust_remote_code=True,
        padding_side='right'
    )
    
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
        tokenizer.pad_token_id = tokenizer.eos_token_id
    
    # Load model - NO device_map for FSDP!
    print("🤖 Loading model for FSDP...")
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        quantization_config=bnb_config,
        torch_dtype=compute_dtype,  # Must match bnb_4bit_quant_storage
        trust_remote_code=True,
        attn_implementation=attn_implementation,
        # CRITICAL: No device_map for FSDP!
        device_map=None,
        low_cpu_mem_usage=True
    )
    
    return model, tokenizer, accelerator

def setup_lora_config():
    """Setup LoRA configuration for FSDP"""
    print("🔧 Setting up LoRA configuration...")
    
    lora_config = LoraConfig(
        r=32,  # Higher rank for better performance with 2 GPUs
        lora_alpha=64,
        target_modules="all-linear",  # Target all linear layers
        lora_dropout=0.1,
        bias="none",
        task_type="CAUSAL_LM"
    )
    
    return lora_config

def load_and_prepare_dataset(tokenizer):
    """Load and prepare training dataset"""
    print("📚 Loading dataset...")
    
    try:
        dataset = load_dataset("thanhkt/manim_code", split="train")
        print(f"📊 Dataset loaded: {len(dataset)} examples")
    except Exception as e:
        print(f"❌ Failed to load dataset: {e}")
        # Fallback to smaller sample
        dataset = load_dataset("thanhkt/manim_code", split="train[:500]")
        print(f"📊 Using sample dataset: {len(dataset)} examples")
    
    # Add EOS token to each example
    def process_example(example):
        instruction = example['instruction']
        output = example['output']
        text = f"### Instruction:\n{instruction}\n\n### Response:\n{output}{tokenizer.eos_token}"
        return {"text": text}
    
    # Process dataset
    dataset = dataset.map(
        process_example,
        num_proc=min(4, multiprocessing.cpu_count()),
        remove_columns=dataset.column_names
    )
    
    return dataset

def create_fsdp_trainer(model, tokenizer, train_dataset, lora_config, accelerator):
    """Create SFT trainer with FSDP configuration"""
    print("🎯 Setting up FSDP trainer...")
    
    # Prepare model for k-bit training
    model = prepare_model_for_kbit_training(model)
    
    # Training arguments optimized for 2x T4
    training_args = SFTConfig(
        output_dir="./manim-qwen-fsdp-qlora",
        num_train_epochs=1,
        per_device_train_batch_size=2,  # Can handle larger batches with FSDP
        gradient_accumulation_steps=4,
        warmup_steps=50,
        learning_rate=1e-4,
        bf16=torch.cuda.is_bf16_supported(),
        fp16=not torch.cuda.is_bf16_supported(),
        logging_steps=5,
        save_strategy="epoch",
        evaluation_strategy="no",  # Disable eval for this example
        save_total_limit=2,
        remove_unused_columns=False,
        dataloader_drop_last=True,
        gradient_checkpointing=True,
        max_seq_length=6144,  # Longer sequences with FSDP
        packing=True,  # Enable packing for efficiency
        dataset_text_field="text",
        # FSDP specific settings
        dataloader_pin_memory=False,
        dataloader_num_workers=0,
        optim="adamw_torch",
        max_grad_norm=1.0,
        weight_decay=0.01,
        lr_scheduler_type="cosine",
        report_to="none"  # Disable reporting for simplicity
    )
    
    # Create trainer
    trainer = SFTTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        tokenizer=tokenizer,
        peft_config=lora_config,
    )
    
    # Setup FSDP auto wrap policy
    if hasattr(trainer.accelerator.state, 'fsdp_plugin') and trainer.accelerator.state.fsdp_plugin is not None:
        fsdp_plugin = trainer.accelerator.state.fsdp_plugin
        fsdp_plugin.auto_wrap_policy = fsdp_auto_wrap_policy(trainer.model)
        print("✅ FSDP auto wrap policy configured")
    else:
        print("⚠️  No FSDP plugin detected")
    
    return trainer

def print_gpu_memory(stage=""):
    """Print GPU memory usage"""
    if torch.cuda.is_available():
        print(f"📊 GPU Memory {stage}:")
        for i in range(torch.cuda.device_count()):
            allocated = torch.cuda.memory_allocated(i) / (1024**3)
            reserved = torch.cuda.memory_reserved(i) / (1024**3)
            print(f"  GPU {i}: {allocated:.2f}GB allocated, {reserved:.2f}GB reserved")

def main():
    """Main training function"""
    print("🚀 Starting Manim FSDP + QLoRA Fine-tuning")
    print(f"⏰ Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # Setup environment
        gpu_count = setup_environment()
        
        # Load model and tokenizer
        model, tokenizer, accelerator = load_model_and_tokenizer()
        print_gpu_memory("after model loading")
        
        # Setup LoRA config
        lora_config = setup_lora_config()
        
        # Load dataset
        train_dataset = load_and_prepare_dataset(tokenizer)
        
        # Create trainer
        trainer = create_fsdp_trainer(model, tokenizer, train_dataset, lora_config, accelerator)
        
        print_gpu_memory("before training")
        
        # Start training
        print("\n🚀 Starting FSDP training...")
        start_time = time.time()
        
        trainer.train()
        
        end_time = time.time()
        training_time = end_time - start_time
        
        print(f"\n✅ Training completed successfully!")
        print(f"⏱️  Training time: {training_time/60:.1f} minutes")
        print_gpu_memory("after training")
        
        # Save model in FULL_STATE_DICT format
        print("\n💾 Saving model...")
        if trainer.accelerator.state.fsdp_plugin is not None:
            trainer.accelerator.state.fsdp_plugin.set_state_dict_type("FULL_STATE_DICT")
        
        trainer.save_model("./manim-qwen-fsdp-qlora-final")
        print("💾 Model saved to ./manim-qwen-fsdp-qlora-final")
        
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