import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from transformers import AutoTokenizer
from tqdm import tqdm

# --- Configuration ---
DATA_FILE = "teacher_generated_data.jsonl"
MODEL_NAME = "Qwen/Qwen2.5-Coder-7B-Instruct"
OUTPUT_PLOT_FILE = "teacher_data_sequence_length_analysis.png"

def format_prompt(question, reasoning, code):
    """Formats the data into the Qwen2 chat template for tokenization."""
    # This is a simplified representation. The actual tokenizer applies a more complex template.
    # However, for length analysis, concatenating the core content is sufficient and fast.
    return (
        f"<|im_start|>user\\n{question}<|im_end|>\\n"
        f"<|im_start|>assistant\\n{reasoning}\\n\\n```python\\n{code}\\n```<|im_end|>"
    )

def analyze_lengths():
    """
    Loads the generated data, tokenizes it, and performs a sequence length analysis.
    """
    print(f"Loading tokenizer for {MODEL_NAME}...")
    # use_fast=True is important for performance
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, use_fast=True)

    print(f"Loading and filtering successfully parsed data from {DATA_FILE}...")
    successful_records = []
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            record = json.loads(line)
            if record.get("parsed") and record.get("parsed_data"):
                successful_records.append(record)
    
    if not successful_records:
        print("No successfully parsed records found. Exiting.")
        return

    print(f"Found {len(successful_records)} successful records. Formatting and tokenizing...")
    
    # Using list comprehension with tqdm for a progress bar
    token_lengths = [
        len(tokenizer.encode(format_prompt(
            rec["original_question"],
            rec["parsed_data"]["reasoning_trace"],
            rec["parsed_data"]["manim_code"]
        )))
        for rec in tqdm(successful_records, desc="Tokenizing records")
    ]

    # --- Analysis and Plotting ---
    series = pd.Series(token_lengths)
    stats = series.describe(percentiles=[0.5, 0.75, 0.90, 0.95, 0.99])
    print("\\n--- Sequence Length Statistics ---")
    print(stats)
    
    # Plotting
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    fig.suptitle('Sequence Length Analysis for Teacher-Generated Data', fontsize=16)

    # Histogram
    ax1.hist(series, bins=50, color='skyblue', edgecolor='black')
    ax1.set_title('Histogram of Token Lengths')
    ax1.set_xlabel('Token Length')
    ax1.set_ylabel('Frequency')
    ax1.axvline(series.mean(), color='r', linestyle='--', label=f'Mean: {series.mean():.2f}')
    ax1.axvline(series.median(), color='g', linestyle='--', label=f'Median: {series.median():.2f}')
    ax1.legend()

    # Cumulative Distribution Function (CDF)
    series_sorted = np.sort(series)
    cdf = np.arange(1, len(series_sorted) + 1) / len(series_sorted)
    ax2.plot(series_sorted, cdf, marker='.', linestyle='none')
    ax2.set_title('Cumulative Distribution Function (CDF)')
    ax2.set_xlabel('Token Length')
    ax2.set_ylabel('Cumulative Probability')
    ax2.grid(True)
    
    # Add percentile lines to CDF
    for percentile in [0.90, 0.95, 0.99]:
        value = series.quantile(percentile)
        ax2.axhline(y=percentile, color='r', linestyle='--', 
                    label=f'{int(percentile*100)}th Percentile: {int(value)} tokens')
        ax2.axvline(x=value, color='r', linestyle='--')

    ax2.legend()
    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    
    # Save the plot
    plt.savefig(OUTPUT_PLOT_FILE)
    print(f"\\nAnalysis complete. Plot saved to '{OUTPUT_PLOT_FILE}'")


if __name__ == "__main__":
    analyze_lengths() 