import hashlib
from pathlib import Path
from typing import Dict, List

import pyarrow as pa  # noqa: F401 – used by pandas parquet engine
import pandas as pd
from datasets import load_dataset, Dataset, concatenate_datasets
from huggingface_hub import hf_hub_download

OUTPUT_PATH = Path("data/final_manim_dataset.parquet")

# ----------------------------------------------------------------------------
# Helper: deterministic hash for deduplication
# ----------------------------------------------------------------------------

def _hash_row(instr: str, code: str) -> str:
    return hashlib.sha256((instr + "||" + code).encode()).hexdigest()

# ----------------------------------------------------------------------------
# Per-dataset processors
# ----------------------------------------------------------------------------

# 1. bespoke-manim ------------------------------------------------------------

def load_bespoke() -> Dataset:
    ds = load_dataset("bespokelabs/bespoke-manim", split="train", streaming=False)

    def cast(row):
        instr = (row.get("question") or row.get("title") or row.get("subject") or "").strip()
        if not instr:
            instr = row.get("narration", "").split(".\n")[0].strip()
        code = (row.get("python_code") or "").strip()
        return {"instruction": instr, "code": code, "source": "bespokelabs/bespoke-manim"}

    return ds.map(cast, remove_columns=ds.column_names)

# 2. Edoh/manim_python --------------------------------------------------------

def load_edoh() -> Dataset:
    ds = load_dataset("Edoh/manim_python", split="train", streaming=False)
    return ds.map(
        lambda r: {
            "instruction": str(r["instruction"]).strip(),
            "code": str(r["output"]).strip(),
            "source": "Edoh/manim_python",
        }
    )

# 3. generative-manim human feedback -----------------------------------------

def load_feedback() -> Dataset:
    ds = load_dataset("generative-manim/generative-manim-human-feedback", split="train", streaming=False)
    return ds.map(
        lambda r: {
            "instruction": str(r.get("Prompt", r.get("prompt", ""))).strip(),
            "code": str(r.get("Code", r.get("chosen", ""))).strip(),
            "source": "generative-manim/generative-manim-human-feedback",
        }
    )

# 4. pimpalgaonkar/manim_animations_10k -------------------------------------

def load_pimpalgaonkar() -> Dataset:
    ds = load_dataset("pimpalgaonkar/manim_animations_10k", split="train", streaming=False)
    def cast(r):
        parts = []
        for key in ("title", "question", "subject"):
            txt = r.get(key)
            if txt and isinstance(txt, str):
                parts.append(txt.strip())
        narr = r.get("narration", "").strip()
        if narr:
            # Use only first 3 sentences of narration for brevity
            sent_split = narr.split(".")
            narr_excerpt = ".".join(sent_split[:3]).strip()
            if narr_excerpt:
                parts.append(narr_excerpt)
        instr = "\n\n".join(parts)
        code = (r.get("python_code") or "").strip()
        return {"instruction": instr, "code": code, "source": "pimpalgaonkar/manim_animations_10k"}
    return ds.map(cast, remove_columns=ds.column_names)

# 5. shekhar98/manim_community_and_documentation_code -----------------------

def load_shekhar() -> Dataset:
    ds = load_dataset("shekhar98/manim_community_and_documentation_code", split="train", streaming=False)
    col_instr = "prompt" if "prompt" in ds.column_names else ds.column_names[0]
    col_code = "response" if "response" in ds.column_names else ds.column_names[-1]
    def cast(r):
        instr_parts = [str(r.get(col_instr, "")).strip()]
        # original_prompt may carry context – append if present
        orig = r.get("original_prompt")
        if orig and isinstance(orig, str) and orig.strip():
            instr_parts.append(orig.strip())
        instr = "\n\n".join(instr_parts)
        code = str(r.get(col_code, "")).strip()
        return {"instruction": instr, "code": code, "source": "shekhar98/manim_community_and_documentation_code"}
    return ds.map(cast, remove_columns=ds.column_names)

# 6. Noxus09/manim-dataset ---------------------------------------------------

def load_noxus() -> Dataset:
    ds = load_dataset("Noxus09/manim-dataset", split="train", streaming=False)
    return ds.map(lambda r: {"instruction": str(r.get("prompt", "")).strip(),
                             "code": str(r.get("Code", r.get("code", ""))).strip(),
                             "source": "Noxus09/manim-dataset"})

# 7. SuienR/ManimBench-v1 ----------------------------------------------------

def load_manimbench() -> Dataset:
    try:
        ds = load_dataset("SuienR/ManimBench-v1", split="train", streaming=False)
    except Exception:
        # fallback to raw parquet
        parquet_path = hf_hub_download(
            repo_id="SuienR/ManimBench-v1",
            filename="manim_sft_dataset_train.parquet",
            repo_type="dataset",
        )
        ds = load_dataset("parquet", data_files=parquet_path, split="train")

    def cast(r):
        desc = r.get("Reviewed Description") or r.get("Generated Description") or ""
        instr_parts = [str(desc).strip()]
        typ = r.get("Type")
        if typ and isinstance(typ, str):
            instr_parts.append(f"Difficulty: {typ.strip()}")
        instr = "\n\n".join(instr_parts)
        return {"instruction": instr, "code": str(r.get("Code", "")).strip(), "source": "SuienR/ManimBench-v1"}

    return ds.map(cast, remove_columns=ds.column_names)

# ----------------------------------------------------------------------------
# Build combined dataset
# ----------------------------------------------------------------------------

def build() -> Dataset:
    all_sets: List[Dataset] = [
        load_bespoke(),
        load_edoh(),
        load_feedback(),
        load_pimpalgaonkar(),
        load_shekhar(),
        load_noxus(),
        load_manimbench(),
    ]
    combined = concatenate_datasets(all_sets)

    # Basic cleanup – drop empties
    combined = combined.filter(lambda r: r["instruction"] and r["code"])

    # deduplicate
    combined = combined.add_column("_hash", [
        _hash_row(r["instruction"], r["code"]) for r in combined
    ])

    seen = set()
    def uniq(r):
        h = r["_hash"]
        if h in seen:
            return False
        seen.add(h)
        return True

    combined = combined.filter(uniq)
    combined = combined.remove_columns(["_hash"])
    return combined


def main():
    combined = build()
    print(f"Final curated dataset size: {len(combined):,} rows")
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    combined.to_parquet(str(OUTPUT_PATH))
    print(f"Saved → {OUTPUT_PATH}")


if __name__ == "__main__":
    main() 