import json
import pandas as pd

def jsonl_to_parquet(jsonl_path: str, parquet_path: str):
    records = []
    with open(jsonl_path, 'r') as f:
        for line in f:
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            # Only keep entries where parsing succeeded
            if not obj.get('parsed', False):
                continue
            parsed_data = obj.get('parsed_data')
            if not isinstance(parsed_data, dict):
                continue
            reasoning = parsed_data.get('reasoning_trace')
            code = parsed_data.get('manim_code')
            instruction = obj.get('original_question') or obj.get('instruction') or None
            # Skip if any part missing or empty
            if not instruction or not reasoning or not code:
                continue
            # Clean strings
            instruction = str(instruction).strip()
            reasoning = str(reasoning).strip()
            code = str(code).strip()
            if not instruction or not reasoning or not code:
                continue
            records.append({
                'instruction': instruction,
                'reasoning': reasoning,
                'code': code
            })
    if not records:
        raise ValueError("No valid records found in JSONL after filtering.")
    df = pd.DataFrame(records)
    df.to_parquet(parquet_path, engine='pyarrow', index=False)
    print(f"Saved {len(df)} examples to {parquet_path}")

if __name__ == "__main__":
    jsonl_to_parquet("teacher_generated_data.jsonl", "final_manim_reasoning.parquet")
