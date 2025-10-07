"""
Data Utilities for Manim Code Generator
=======================================

Utility functions for loading, processing, and formatting datasets.
"""

import pandas as pd
from datasets import Dataset, load_dataset as hf_load_dataset
import logging

logger = logging.getLogger(__name__)

def load_dataset(data_path, split="train"):
    """
    Load dataset from various formats.
    
    Args:
        data_path: Path to the dataset file
        split: Dataset split to load
        
    Returns:
        HuggingFace Dataset object
    """
    logger.info(f"Loading dataset from {data_path}")
    
    if data_path.endswith('.parquet'):
        dataset = hf_load_dataset("parquet", data_files=data_path, split=split)
    elif data_path.endswith('.jsonl') or data_path.endswith('.json'):
        dataset = hf_load_dataset("json", data_files=data_path, split=split)
    elif data_path.endswith('.csv'):
        dataset = hf_load_dataset("csv", data_files=data_path, split=split)
    else:
        raise ValueError(f"Unsupported file format: {data_path}")
    
    logger.info(f"Dataset loaded with {len(dataset)} rows")
    return dataset

def format_prompt(instruction, response=None, reasoning=None, template_type="sft"):
    """
    Format prompts for different training/inference scenarios.
    
    Args:
        instruction: The instruction text
        response: The response/code text (optional)
        reasoning: The reasoning text (optional)
        template_type: Type of template ("sft", "reasoning", "inference")
        
    Returns:
        Formatted prompt string
    """
    if template_type == "sft":
        prompt = f"### Instruction:\n{instruction}\n\n"
        if response:
            prompt += f"### Response:\n```python\n{response}\n```"
        else:
            prompt += "### Response:\n"
        return prompt
    
    elif template_type == "reasoning":
        prompt = f"### Instruction:\n{instruction}\n\n"
        if reasoning:
            prompt += f"### Reasoning:\n{reasoning}\n\n"
        if response:
            prompt += f"### Response:\n```python\n{response}\n```"
        else:
            prompt += "### Response:\n"
        return prompt
    
    elif template_type == "inference":
        return f"### Instruction:\n{instruction}\n\n### Response:\n"
    
    elif template_type == "reasoning_inference":
        return f"### Instruction:\n{instruction}\n\n### Reasoning:\n"
    
    else:
        raise ValueError(f"Unknown template type: {template_type}")

def prepare_sft_dataset(dataset, text_column_name="text"):
    """
    Prepare dataset for SFT training by formatting prompts.
    
    Args:
        dataset: Input dataset
        text_column_name: Name of the text column to create
        
    Returns:
        Formatted dataset with text column
    """
    def formatting_function(examples):
        formatted_texts = []
        for i in range(len(examples['instruction'])):
            instruction = examples['instruction'][i]
            code = examples.get('code', [None] * len(examples['instruction']))[i]
            
            if instruction and code:
                text = format_prompt(instruction, code, template_type="sft")
                formatted_texts.append(text)
            else:
                formatted_texts.append("")
        
        return {text_column_name: formatted_texts}
    
    formatted_dataset = dataset.map(
        formatting_function,
        batched=True,
        remove_columns=[col for col in dataset.column_names if col != text_column_name]
    )
    
    # Filter out empty texts
    formatted_dataset = formatted_dataset.filter(lambda x: len(x[text_column_name]) > 0)
    
    logger.info(f"SFT dataset prepared with {len(formatted_dataset)} examples")
    return formatted_dataset

def prepare_reasoning_dataset(dataset, text_column_name="text"):
    """
    Prepare dataset for reasoning SFT training.
    
    Args:
        dataset: Input dataset with reasoning column
        text_column_name: Name of the text column to create
        
    Returns:
        Formatted dataset with text column
    """
    def formatting_function(examples):
        formatted_texts = []
        for i in range(len(examples['instruction'])):
            instruction = examples['instruction'][i]
            reasoning = examples.get('reasoning', [None] * len(examples['instruction']))[i]
            code = examples.get('code', [None] * len(examples['instruction']))[i]
            
            if instruction and reasoning and code:
                text = format_prompt(instruction, code, reasoning, template_type="reasoning")
                formatted_texts.append(text)
            else:
                formatted_texts.append("")
        
        return {text_column_name: formatted_texts}
    
    formatted_dataset = dataset.map(
        formatting_function,
        batched=True,
        remove_columns=[col for col in dataset.column_names if col != text_column_name]
    )
    
    # Filter out empty texts
    formatted_dataset = formatted_dataset.filter(lambda x: len(x[text_column_name]) > 0)
    
    logger.info(f"Reasoning dataset prepared with {len(formatted_dataset)} examples")
    return formatted_dataset

def analyze_dataset_lengths(dataset, tokenizer, text_column="text"):
    """
    Analyze sequence lengths in a dataset.
    
    Args:
        dataset: The dataset to analyze
        tokenizer: Tokenizer to use for length calculation
        text_column: Column containing the text
        
    Returns:
        Dictionary with length statistics
    """
    def tokenize_and_count(examples):
        lengths = []
        for text in examples[text_column]:
            tokens = tokenizer(text, return_tensors="pt", truncation=False)
            lengths.append(len(tokens.input_ids[0]))
        return {"length": lengths}
    
    # Tokenize and get lengths
    length_dataset = dataset.map(tokenize_and_count, batched=True)
    lengths = length_dataset["length"]
    
    import numpy as np
    
    stats = {
        "count": len(lengths),
        "mean": np.mean(lengths),
        "std": np.std(lengths),
        "min": np.min(lengths),
        "max": np.max(lengths),
        "median": np.median(lengths),
        "p95": np.percentile(lengths, 95),
        "p99": np.percentile(lengths, 99)
    }
    
    logger.info(f"Dataset length analysis: {stats}")
    return stats

def create_sample_instructions():
    """
    Create a list of sample instructions for testing.
    
    Returns:
        List of sample instruction strings
    """
    return [
        "Create a red circle that moves from left to right across the screen",
        "Show text 'Hello Manim' that writes itself, then fades out",
        "A blue square that rotates 360 degrees while changing color",
        "Two circles that collide in the center and create a flash effect",
        "A sine wave that draws itself from left to right with a moving dot",
        "Mathematical equation that appears term by term: x^2 + 2x + 1 = (x+1)^2",
        "A pendulum swinging back and forth with its trajectory traced",
        "Three colorful balls bouncing around the screen with trails",
        "Text that transforms from 'MATH' to mathematical symbols",
        "A graph that animates plotting points and drawing connecting lines"
    ]

def save_dataset(dataset, output_path):
    """
    Save dataset to file.
    
    Args:
        dataset: Dataset to save
        output_path: Output file path
    """
    if output_path.endswith('.parquet'):
        dataset.to_parquet(output_path)
    elif output_path.endswith('.json') or output_path.endswith('.jsonl'):
        dataset.to_json(output_path)
    elif output_path.endswith('.csv'):
        dataset.to_csv(output_path)
    else:
        raise ValueError(f"Unsupported output format: {output_path}")
    
    logger.info(f"Dataset saved to {output_path}")

def split_dataset(dataset, train_ratio=0.8, seed=42):
    """
    Split dataset into train and validation sets.
    
    Args:
        dataset: Dataset to split
        train_ratio: Ratio for training set
        seed: Random seed
        
    Returns:
        Tuple of (train_dataset, val_dataset)
    """
    dataset = dataset.shuffle(seed=seed)
    split_point = int(len(dataset) * train_ratio)
    
    train_dataset = dataset.select(range(split_point))
    val_dataset = dataset.select(range(split_point, len(dataset)))
    
    logger.info(f"Dataset split: {len(train_dataset)} train, {len(val_dataset)} validation")
    return train_dataset, val_dataset 