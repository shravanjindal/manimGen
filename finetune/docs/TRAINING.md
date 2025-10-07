# Training Guide

This guide covers the complete training process for the Manim code generator models.

## Overview

The training process consists of two main stages:

1. **SFT (Supervised Fine-Tuning)**: Basic instruction-following training
2. **Reasoning SFT**: Enhanced training with step-by-step reasoning

## Stage 1: SFT Training

### Data Requirements

- **Format**: Instruction-code pairs
- **Size**: ~2,000+ examples recommended
- **Quality**: Clean, working Manim code with clear instructions

### Training Command

```bash
python training/sft_training.py \
    --data_path data/final/final_manim_dataset.parquet \
    --output_dir models/my_sft_adapter \
    --batch_size 1 \
    --accumulation_steps 8 \
    --epochs 3 \
    --learning_rate 2e-4 \
    --use_fp16
```

### Key Parameters

- `batch_size`: Keep at 1 for memory efficiency
- `accumulation_steps`: Increase to simulate larger batch sizes
- `epochs`: 3-5 epochs typically sufficient
- `learning_rate`: 2e-4 works well for most cases

### Memory Optimization

For GPU memory constraints:

```bash
# Reduce max sequence length
--max_seq_length 1024

# Use more aggressive accumulation
--accumulation_steps 16

# Enable gradient checkpointing (automatically enabled)
```

## Stage 2: Reasoning Training

### Data Requirements

- **Format**: Instruction-reasoning-code triplets
- **Dependency**: Requires completed SFT adapter
- **Size**: 500-1,000 examples sufficient

### Training Command

```bash
python training/reasoning_training.py \
    --data_path data/final/final_manim_reasoning.parquet \
    --adapter_path models/my_sft_adapter \
    --output_dir models/my_reasoning_adapter \
    --batch_size 1 \
    --accumulation_steps 8 \
    --epochs 3 \
    --learning_rate 2e-4
```

### Important Notes

- Always start from a completed SFT adapter
- Reasoning training typically requires fewer epochs
- Monitor loss carefully to avoid overfitting

## Multi-GPU Training

### FSDP Setup

For multiple GPUs (2x T4 or similar):

```bash
# Edit training/fsdp_config.yaml if needed
bash training/launch_fsdp_training.sh
```

### Configuration

Key FSDP settings in `fsdp_config.yaml`:

```yaml
fsdp_config:
  fsdp_sharding_strategy: "FULL_SHARD"
  fsdp_cpu_ram_efficient_loading: true
  fsdp_transformer_layer_cls_to_wrap: "Qwen2DecoderLayer"
```

### Memory Distribution

- **2x T4 (15GB each)**: Can handle larger batch sizes
- **Automatic sharding**: Model weights distributed across GPUs
- **CPU offloading**: Used for optimizer states

## Training Monitoring

### Loss Tracking

Monitor these metrics during training:

- **Training loss**: Should decrease steadily
- **Learning rate**: Constant schedule typically used
- **Memory usage**: Watch for OOM errors

### Early Stopping

Stop training if:

- Loss plateaus for multiple epochs
- Validation performance degrades
- Memory issues persist

### Checkpointing

Models are saved every 50 steps by default:

```bash
--save_steps 50
--logging_steps 10
```

## Data Preparation

### SFT Dataset Format

```json
{
  "instruction": "Create a red circle that moves left to right",
  "code": "from manim import *\n\nclass MyScene(Scene):\n    def construct(self):\n        circle = Circle(color=RED)\n        self.play(circle.animate.shift(RIGHT*3))"
}
```

### Reasoning Dataset Format

```json
{
  "instruction": "Create a bouncing ball animation",
  "reasoning": "1. Create a circle to represent the ball\n2. Use sine wave for bouncing motion\n3. Animate position over time",
  "code": "from manim import *\n\nclass BouncingBall(Scene):\n    def construct(self):\n        ball = Circle(radius=0.2, color=RED)\n        # ... animation code"
}
```

### Data Quality Guidelines

1. **Working code**: All examples should run without errors
2. **Clear instructions**: Specific and actionable
3. **Diverse patterns**: Cover different animation types
4. **Proper formatting**: Consistent code style

## Troubleshooting

### Common Training Issues

#### CUDA OOM Errors

```bash
# Reduce batch size
--batch_size 1

# Increase accumulation steps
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

# Enable gradient checkpointing (automatic)
```

#### Loss Not Decreasing

- Check data quality and formatting
- Verify learning rate (try 1e-4 or 5e-4)
- Ensure sufficient training data

#### Adapter Loading Errors

- Verify adapter path exists
- Check model compatibility
- Ensure base model matches training

### Hardware Recommendations

#### Minimum Requirements
- **GPU**: 16GB VRAM (P100, V100, T4)
- **RAM**: 32GB system RAM
- **Storage**: 50GB free space

#### Optimal Setup
- **GPU**: 24GB+ VRAM (RTX 3090, A5000)
- **RAM**: 64GB+ system RAM
- **Storage**: SSD with 100GB+ free space

## Advanced Topics

### Custom LoRA Configuration

Modify LoRA settings for different model sizes:

```python
lora_config = LoraConfig(
    r=16,           # Rank (higher = more parameters)
    lora_alpha=32,  # Scaling factor
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
    lora_dropout=0.05,
)
```

### Learning Rate Scheduling

Experiment with different schedules:

```bash
--lr_scheduler_type cosine
--warmup_ratio 0.05
```

### Validation During Training

Add validation set for monitoring:

```python
# Split dataset
train_dataset, val_dataset = split_dataset(dataset, train_ratio=0.9)

# Add validation to trainer
trainer = SFTTrainer(
    ...
    eval_dataset=val_dataset,
    evaluation_strategy="steps",
    eval_steps=100,
)
```

## Next Steps

After successful training:

1. **Test the model**: Use inference scripts to validate
2. **Compare models**: Evaluate SFT vs reasoning versions
3. **Fine-tune further**: Adjust hyperparameters as needed
4. **Deploy**: Set up inference pipeline for production use 