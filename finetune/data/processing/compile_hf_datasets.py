import hashlib
from pathlib import Path
from typing import List, Dict

import pandas as pd
from datasets import load_dataset, Dataset, concatenate_datasets
import re, textwrap

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
# Hugging Face datasets we care about and how to map their columns to a common
# schema. Feel free to extend this list.
DATASETS_CONFIG = {
    "generaleoley/manim-codegen": {
        "split": "train",
        # The dataset has a single text field containing prompt and code. We will
        # split them by a delimiter. Empirically the "### Solution" marker works
        # for the majority of rows. Fall back to a simple first line split.
        "processor": "_process_manim_codegen",
    },
    "Edoh/manim_python": {
        "split": "train",
        "instruction_col": "instruction",
        "code_col": "output",
    },
    "thanhkt/manim_code": {
        "split": "train",
        "instruction_col": "input",
        "code_col": "output",
    },
    "generative-manim/generative-manim-human-feedback": {
        "split": "train",
        "processor": "_process_hf_feedback",
    },
}

# Output location
OUTPUT_PATH = Path("data/compiled_manim_dataset.parquet")


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _hash_example(example: Dict[str, str]) -> str:
    """Create a stable hash for de-duplication."""
    key = (example["instruction"] + "||" + example["code"] + "||" + example.get("source", "")).encode("utf-8")
    return hashlib.sha256(key).hexdigest()


def _process_manim_codegen(ds: Dataset) -> Dataset:
    """Parse generaleoley/manim-codegen into instruction/code columns."""
    def split(row):
        raw = row.get("text", "")
        m = re.compile(r"```(?:python|manim)?\s*([\s\S]*?)```", re.MULTILINE).search(raw)
        if m:
            code = m.group(1).strip()
            instr = raw[: m.start()].strip()
        else:  # fallback – first paragraph = instruction, rest = code
            parts = raw.split("\n", 1)
            instr = parts[0].strip()
            code = parts[1].strip() if len(parts) > 1 else ""
        # normalise code
        if code and "from manim" not in code:
            code = "from manim import *\n\n" + textwrap.dedent(code)
        return {"instruction": instr, "code": code}
    return ds.map(split, remove_columns=ds.column_names)


def _process_hf_feedback(ds: Dataset) -> Dataset:
    """Use only the prompt and chosen columns from the human feedback dataset."""
    return ds.map(lambda r: {"instruction": r.get("prompt", "").strip(),
                             "code": r.get("chosen", "").strip()})


PROCESSOR_DISPATCH = {
    "_process_manim_codegen": _process_manim_codegen,
    "_process_hf_feedback": _process_hf_feedback,
}


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def load_and_normalise() -> Dataset:
    """Load the configured datasets and normalise to common columns."""
    all_dsets: List[Dataset] = []

    for repo, cfg in DATASETS_CONFIG.items():
        print(f"Loading {repo}…")
        split = cfg.get("split", "train")
        ds = load_dataset(repo, split=split, streaming=False)  # download to disk

        processor_name = cfg.get("processor")
        if processor_name:
            ds = PROCESSOR_DISPATCH[processor_name](ds)
        else:
            instr_col = cfg["instruction_col"]
            code_col = cfg["code_col"]
            ds = ds.rename_columns({instr_col: "instruction", code_col: "code"})
            # Keep only the two columns
            keep_cols = [c for c in ds.column_names if c in {"instruction", "code"}]
            ds = ds.remove_columns([c for c in ds.column_names if c not in keep_cols])

        ds = ds.add_column("source", [repo] * len(ds))  # track provenance
        all_dsets.append(ds)

    print("Concatenating datasets…")
    combined = concatenate_datasets(all_dsets)

    # Basic cleanup
    combined = combined.filter(lambda ex: len(ex["instruction"]) > 0 and len(ex["code"]) > 0)

    # Remove duplicates based on hash
    print("Removing exact duplicates…")
    combined = combined.map(lambda ex: {"_hash": _hash_example(ex)})
    unique_hashes = set()

    def dedup(example):
        h = example["_hash"]
        if h in unique_hashes:
            return False
        unique_hashes.add(h)
        return True

    combined = combined.filter(dedup)
    combined = combined.remove_columns(["_hash"])

    return combined


def main():
    combined = load_and_normalise()
    print(f"Final combined dataset size: {len(combined):,} rows")
    # Save to Parquet for efficient loading later
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    print(f"Saving to {OUTPUT_PATH}…")
    combined.to_parquet(str(OUTPUT_PATH))
    print("Done.")


if __name__ == "__main__":
    main() 