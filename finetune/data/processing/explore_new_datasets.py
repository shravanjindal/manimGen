import pandas as pd
from datasets import load_dataset
from rich.console import Console
from rich.table import Table
from huggingface_hub import hf_hub_download

console = Console()

DATASETS = {
    "pimpalgaonkar/manim_animations_10k": 50,
    "shekhar98/manim_community_and_documentation_code": 50,
    "Noxus09/manim-dataset": 50,
    "SuienR/ManimBench-v1": 50,
}

def show_dataset(name, n):
    console.rule(f"[bold yellow]{name}")
    ds = None
    try:
        ds = load_dataset(name, split="train", streaming=False)
    except Exception:
        # Fallback for datasets with problematic script (e.g. SuienR/ManimBench-v1)
        if name == "SuienR/ManimBench-v1":
            parquet_path = hf_hub_download(
                repo_id=name,
                filename="manim_sft_dataset_train.parquet",  # file at repo root
                repo_type="dataset",
            )
            ds = load_dataset("parquet", data_files=parquet_path, split="train")
        else:
            raise
    console.print(f"Rows: {len(ds):,}")
    console.print(f"Columns: {list(ds.column_names)}")
    # show first n rows in a table with first few chars for each column
    sample = ds.select(range(min(n, len(ds))))
    for idx, row in enumerate(sample):
        table = Table(title=f"Row {idx}")
        for col in ds.column_names:
            table.add_column(col)
        row_vals = [str(row[c])[:120].replace("\n", " ") for c in ds.column_names]
        table.add_row(*row_vals)
        console.print(table)
        if idx == 2:  # only first 3 rows verbose
            break


def main():
    for name, n in DATASETS.items():
        show_dataset(name, n)

if __name__ == "__main__":
    main() 