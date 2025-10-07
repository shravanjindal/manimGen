# Training Scripts

This directory contains all the training scripts and configurations for the Manim code generator models.

## Scripts Overview

### `sft_training.py` - Single GPU SFT Training
Basic supervised fine-tuning for single GPU setups.

**Usage:**
```bash
python training/sft_training.py \
    --data_path data/final/final_manim_dataset.parquet \
    --output_dir models/my_sft_adapter \
    --epochs 3 \
    --learning_rate 2e-4
```

**Memory Requirements:** 15GB+ VRAM

### `reasoning_training.py` - Reasoning Enhancement
Second-stage training that adds reasoning capabilities to an existing SFT adapter.

**Usage:**
```bash
python training/reasoning_training.py \
    --data_path data/final/final_manim_reasoning.parquet \
    --adapter_path models/my_sft_adapter \
    --output_dir models/my_reasoning_adapter \
    --epochs 3
```

**Prerequisites:** Completed SFT adapter

### `multi_gpu_training.py` - Multi-GPU FSDP Training
Advanced training script for multiple GPU setups using FSDP.

**Usage:**
```bash
bash training/launch_fsdp_training.sh
```

**Requirements:** 2+ GPUs, modified script for your specific setup

## Configuration Files

### `fsdp_config.yaml`
FSDP (Fully Sharded Data Parallel) configuration for multi-GPU training.

Key settings:
- Sharding strategy: FULL_SHARD
- CPU offloading for optimizer states
- Transformer layer wrapping

### `launch_fsdp_training.sh`
Shell script to launch multi-GPU training with proper environment setup.

## Training Workflow

### 1. Basic SFT Training
Start with basic instruction-following training:

```bash
# Train on instruction-code pairs
python training/sft_training.py \
    --data_path data/final/final_manim_dataset.parquet \
    --output_dir models/sft_adapter \
    --batch_size 1 \
    --accumulation_steps 8 \
    --epochs 3 \
    --learning_rate 2e-4 \
    --use_fp16
```

**Expected output:**
- Adapter saved to `models/sft_adapter/`
- Training loss should decrease steadily
- Training time: ~2-3 hours on P100

### 2. Reasoning Enhancement
Add reasoning capabilities to the SFT model:

```bash
# Continue training with reasoning data
python training/reasoning_training.py \
    --data_path data/final/final_manim_reasoning.parquet \
    --adapter_path models/sft_adapter \
    --output_dir models/reasoning_adapter \
    --epochs 3
```

**Expected output:**
- Enhanced adapter saved to `models/reasoning_adapter/`
- Model learns to generate reasoning before code
- Training time: ~1-2 hours on P100

### 3. Testing Trained Models
Validate your trained models:

```bash
# Test SFT model
python inference/simple_inference.py \
    --adapter_path models/sft_adapter \
    --instruction "Create a red circle"

# Test reasoning model
python inference/simple_inference.py \
    --adapter_path models/reasoning_adapter \
    --instruction "Create a red circle" \
    --reasoning_mode
```

## Memory Management

### Single GPU Optimization
For memory-constrained setups:

```bash
# Minimal memory usage
python training/sft_training.py \
    --data_path data/final/final_manim_dataset.parquet \
    --output_dir models/sft_adapter \
    --batch_size 1 \
    --accumulation_steps 16 \
    --max_seq_length 1024 \
    --use_fp16
```

### Multi-GPU Setup
For faster training with multiple GPUs:

1. Edit `launch_fsdp_training.sh` for your setup
2. Modify paths in `multi_gpu_training.py`
3. Run: `bash training/launch_fsdp_training.sh`

## Monitoring Training

### Key Metrics to Watch
- **Training loss**: Should decrease steadily
- **Memory usage**: Should stay below GPU limits
- **Learning rate**: Remains constant in default setup
- **Step time**: Indicates training speed

### Common Issues and Solutions

#### CUDA OOM (Out of Memory)
```bash
# Reduce batch size
--batch_size 1

# Increase gradient accumulation
--accumulation_steps 16

# Reduce sequence length
--max_seq_length 1024
```

#### Slow Training
```bash
# Enable mixed precision
--use_fp16

# Use efficient optimizer
--optim paged_adamw_8bit

# Check data loading speed
```

#### Loss Not Decreasing
- Verify data quality and formatting
- Check learning rate (try 1e-4 or 5e-4)
- Ensure sufficient training data
- Validate model/adapter compatibility

## Advanced Configuration

### Custom LoRA Settings
Modify LoRA parameters in the training scripts:

```python
lora_config = LoraConfig(
    r=16,                    # Rank (higher = more parameters)
    lora_alpha=32,          # Scaling factor
    lora_dropout=0.05,      # Dropout rate
    target_modules=[        # Which layers to adapt
        "q_proj", "k_proj", "v_proj", "o_proj",
        "gate_proj", "up_proj", "down_proj"
    ],
)
```

### Learning Rate Scheduling
Change from constant to other schedules:

```python
sft_config = SFTConfig(
    lr_scheduler_type="cosine",    # or "linear", "polynomial"
    warmup_ratio=0.05,             # Warmup steps ratio
    # ... other parameters
)
```

### Validation During Training
Add validation monitoring:

```python
# Split dataset
train_dataset, val_dataset = split_dataset(dataset, train_ratio=0.9)

# Add to trainer
trainer = SFTTrainer(
    train_dataset=train_dataset,
    eval_dataset=val_dataset,
    evaluation_strategy="steps",
    eval_steps=100,
    # ... other parameters
)
```

## File Organization

After training, your models directory should look like:

```
models/
├── sft_adapter/
│   ├── adapter_config.json
│   ├── adapter_model.safetensors
│   └── README.md
└── reasoning_adapter/
    ├── adapter_config.json
    ├── adapter_model.safetensors
    └── README.md
```

## Next Steps

1. **Test your models** with inference scripts
2. **Compare performance** between SFT and reasoning models
3. **Fine-tune hyperparameters** based on results
4. **Deploy models** for production use

For detailed training documentation, see `docs/TRAINING.md`. 