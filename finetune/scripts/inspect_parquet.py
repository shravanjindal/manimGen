import pandas as pd
import sys

def inspect_parquet(file_path):
    """
    Reads a Parquet file and prints its metadata and head.
    """
    try:
        df = pd.read_parquet(file_path)
        print(f"Successfully loaded {file_path}")
        print("\\n--- Columns ---")
        print(df.columns.tolist())
        print(f"\\n--- Number of Rows ---")
        print(len(df))
        print("\\n--- First 5 Rows ---")
        print(df.head().to_markdown())
    except Exception as e:
        print(f"Error reading Parquet file: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    # The user specified this path
    parquet_path = "/home/yankee/ai/manim_gen/final_manim_reasoning.parquet"
    inspect_parquet(parquet_path) 