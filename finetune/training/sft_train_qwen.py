#!/usr/bin/env python3
"""Supervised fine-tuning script for Qwen/Qwen2.5-* models on the Manim dataset.

Features
--------
* Works with any causal-LM checkpoint on Hugging Face (defaults to Qwen2.5-7B-Instruct).
* Supports parameter-efficient fine-tuning via LoRA (PEFT) and 4-bit QLoRA (bitsandbytes).
* Uses TRL's `SFTTrainer` for simplicity.
* Dataset is loaded from a Parquet file with our unified schema (instruction, code, source).
* Minimal VRAM testing: run the pipeline on a tiny model (e.g. `sshleifer/tiny-gpt2`) by passing
  `--model_name sshleifer/tiny-gpt2 --max_steps 5`.

Usage
-----
$ python sft_train_qwen.py \
    --dataset_path data/final_manim_dataset.parquet \
    --model_name Qwen/Qwen2.5-7B-Instruct \
    --output_dir qwen_manim_sft

For low-VRAM test:
$ python sft_train_qwen.py --dataset_path data/final_manim_dataset.parquet \
    --model_name sshleifer/tiny-gpt2 \
    --output_dir debug_run --batch_size 1 --max_steps 5 --lora_r 8 --no_bnb_4bit
"""

import argparse
import os
os.environ.setdefault("TRANSFORMERS_NO_TF", "1")

from pathlib import Path
from typing import List

import pandas as pd
from datasets import Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
)
from peft import LoraConfig, get_peft_model
from trl import SFTTrainer

try:
    import bitsandbytes as bnb  # noqa: F401
    BNB_AVAILABLE = True
except ImportError:
    BNB_AVAILABLE = False


def parse_args():
    parser = argparse.ArgumentParser(description="SFT on Manim dataset")
    parser.add_argument("--dataset_path", type=str, default="data/final_manim_dataset.parquet")
    parser.add_argument("--model_name", type=str, default="Qwen/Qwen2.5-7B-Instruct")
    parser.add_argument("--output_dir", type=str, default="qwen_manim_sft")
    parser.add_argument("--max_seq_length", type=int, default=2048)
    parser.add_argument("--batch_size", type=int, default=2)
    parser.add_argument("--grad_accum", type=int, default=4)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--learning_rate", type=float, default=2e-5)
    parser.add_argument("--lora_r", type=int, default=16, help="LoRA rank (0 disables LoRA)")
    parser.add_argument("--lora_alpha", type=int, default=32)
    parser.add_argument("--lora_dropout", type=float, default=0.05)
    parser.add_argument("--max_steps", type=int, default=-1, help="Override epoch training with fixed steps")
    parser.add_argument("--no_bnb_4bit", action="store_true", help="Disable 4-bit quantisation even if bitsandbytes is installed")
    return parser.parse_args()


INSTRUCTION_TEMPLATE = """### Instruction:\n{instruction}\n\n### Response:\n{code}"""


def build_hf_dataset(parquet_path: str) -> Dataset:
    df = pd.read_parquet(parquet_path)
    # basic shuffle for training randomness
    df = df.sample(frac=1.0, random_state=42).reset_index(drop=True)
    def _build_text(row):
        return INSTRUCTION_TEMPLATE.format(instruction=row["instruction"], code=row["code"])
    df["text"] = df.apply(_build_text, axis=1)
    return Dataset.from_pandas(df[["text"]], preserve_index=False)


def main():
    args = parse_args()
    dataset = build_hf_dataset(args.dataset_path)

    # ------------------------------------------------------------------
    # Model & tokenizer
    # ------------------------------------------------------------------
    quantization_config = None
    load_kwargs = {}
    if BNB_AVAILABLE and not args.no_bnb_4bit:
        from transformers import BitsAndBytesConfig
        quantization_config = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_use_double_quant=True,
                                                 bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype="bfloat16")
        load_kwargs["quantization_config"] = quantization_config
        load_kwargs["device_map"] = "auto"
    model = AutoModelForCausalLM.from_pretrained(args.model_name, **load_kwargs)
    tokenizer = AutoTokenizer.from_pretrained(args.model_name, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    # Apply LoRA if requested
    if args.lora_r > 0:
        lora_cfg = LoraConfig(
            r=args.lora_r,
            lora_alpha=args.lora_alpha,
            lora_dropout=args.lora_dropout,
            bias="none",
            target_modules=[
                "q_proj", "v_proj", "k_proj", "o_proj", "gate_proj", "up_proj", "down_proj"
            ],
            task_type="CAUSAL_LM",
        )
        model = get_peft_model(model, lora_cfg)
        model.print_trainable_parameters()

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------
    training_args = TrainingArguments(
        output_dir=args.output_dir,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        num_train_epochs=args.epochs,
        learning_rate=args.learning_rate,
        fp16=True,
        max_steps=args.max_steps,
        logging_steps=10,
        save_strategy="no",
        report_to="none",
    )

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        args=training_args,
        train_dataset=dataset,
        dataset_text_field="text",
        max_seq_length=args.max_seq_length,
        packing=False,
    )

    trainer.train()
    trainer.save_model(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)
    print("Training complete - model saved to", args.output_dir)


if __name__ == "__main__":
    main() 