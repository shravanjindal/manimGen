#!/bin/bash

# Launch script for FSDP + QLoRA Manim training on 2x T4 GPUs
# Based on latest FSDP-QLoRA best practices

echo "🚀 Launching Manim FSDP + QLoRA Training"
echo "📅 $(date)"

# Check GPU availability
echo "🔍 Checking GPUs..."
nvidia-smi --query-gpu=index,name,memory.total --format=csv,noheader,nounits

# Set environment variables for FSDP
export ACCELERATE_USE_FSDP=1
export FSDP_CPU_RAM_EFFICIENT_LOADING=1
export CUDA_LAUNCH_BLOCKING=1
export TOKENIZERS_PARALLELISM=false
export WANDB_DISABLED=true

# Clear GPU memory
echo "🧹 Clearing GPU memory..."
python -c "import torch; torch.cuda.empty_cache()"

# Launch training with accelerate
echo "🚀 Starting FSDP training..."
accelerate launch \
    --config_file fsdp_config.yaml \
    --main_process_port 29500 \
    manim_fsdp_qlora_2gpu.py

echo "✅ Training launch complete!"
echo "📅 $(date)" 