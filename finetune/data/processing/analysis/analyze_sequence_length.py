import pandas as pd
from datasets import load_dataset
from transformers import AutoTokenizer
from tqdm import tqdm

# --- 1. Configuration ---
MODEL_ID = "Qwen/Qwen2.5-Coder-7B-Instruct"
DATA_FILE = "data/final_manim_dataset.parquet"

# --- 2. Load Dataset and Tokenizer ---
print("Loading dataset and tokenizer...")
try:
    dataset = load_dataset("parquet", data_files=DATA_FILE, split="train")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
except Exception as e:
    print(f"Error loading data or tokenizer: {e}")
    exit()

# --- 3. Format and Calculate Lengths ---
print("Calculating sequence lengths...")
lengths = []

def format_text(example):
    if example['instruction'] and example['code']:
        return f"### Instruction:\\n{example['instruction']}\\n\\n### Response:\\n```python\\n{example['code']}\\n```"
    return ""

# Use a loop with tqdm for a progress bar
for example in tqdm(dataset, desc="Tokenizing"):
    text = format_text(example)
    if text:
        tokenized_text = tokenizer(text, add_special_tokens=False)
        lengths.append(len(tokenized_text['input_ids']))

# --- 4. Analyze and Print Results ---
if not lengths:
    print("No valid data found to analyze.")
else:
    df = pd.DataFrame(lengths, columns=["length"])

    print("\\n" + "="*50)
    print("Sequence Length Analysis Results")
    print("="*50)
    print(df.describe(percentiles=[0.50, 0.75, 0.90, 0.95, 0.99]))
    print("="*50)

    # --- 5. Recommendation ---
    percentile_95 = df['length'].quantile(0.95)
    
    recommendation = ""
    if percentile_95 <= 1024:
        recommendation = "1024 is a very efficient choice."
    elif percentile_95 <= 2048:
        recommendation = "2048 is a safe and effective choice, covering most of your data."
    elif percentile_95 <= 4096:
        recommendation = "4096 would be better to avoid losing data, if your hardware supports it."
    else:
        recommendation = "is over 4096. You may need to truncate data or use a model with a larger context window."

    print("\\nRecommendation:")
    print(f"The 95th percentile is at {int(percentile_95)} tokens.")
    print(f"A `max_seq_length` of {recommendation}")
    print("For most fine-tuning, 2048 is a robust starting point.")
    print("="*50) 