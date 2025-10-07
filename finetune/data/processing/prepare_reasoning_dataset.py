import json
import pandas as pd
from datasets import Dataset

def create_reasoning_dataset(input_path, output_path):
    """
    Reads a JSONL file with teacher-generated data, extracts the relevant fields,
    and saves it as a Hugging Face Dataset in Parquet format.
    """
    data = []
    with open(input_path, 'r') as f:
        for line in f:
            try:
                json_line = json.loads(line)
                # The question is the instruction for the model
                instruction = json_line.get("original_question")
                parsed_data = json_line.get("parsed_data", {})
                reasoning = parsed_data.get("reasoning_trace")
                code = parsed_data.get("manim_code")

                if instruction and reasoning and code:
                    data.append({
                        "instruction": instruction,
                        "reasoning": reasoning,
                        "code": code
                    })
            except json.JSONDecodeError:
                print(f"Skipping invalid JSON line: {line.strip()}")

    if not data:
        print("No valid data found. Exiting.")
        return

    # Convert to pandas DataFrame then to Hugging Face Dataset
    df = pd.DataFrame(data)
    hf_dataset = Dataset.from_pandas(df)

    # Save the dataset
    hf_dataset.to_parquet(output_path)
    print(f"Successfully created dataset with {len(df)} records.")
    print(f"Dataset saved to {output_path}")

if __name__ == "__main__":
    # Define file paths
    input_file = "/home/yankee/ai/manim_gen/teacher_generated_data_cleaned.jsonl"
    output_file = "/home/yankee/ai/manim_gen/data/reasoning_manim_dataset.parquet"
    create_reasoning_dataset(input_file, output_file) 