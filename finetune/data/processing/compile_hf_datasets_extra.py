import hashlib
from pathlib import Path
from typing import Dict, List

import pyarrow as pa
from datasets import Dataset, concatenate_datasets, load_dataset

OUTPUT_PATH = Path("data/compiled_manim_dataset_extra.parquet")

DATASETS_CONFIG: Dict[str, Dict] = {
    "bespokelabs/bespoke-manim": {
        "split": "train",
        "processor": "_process_bespoke_manim",
    },
    "Aarif1430/manim": {
        "split": "train",
        "instruction_col": "instruction",
        "code_col": "output",
    },
}


def _hash_row(row: Dict[str, str]) -> str:
    key = (row["instruction"] + "||" + row["code"]).encode()
    return hashlib.sha256(key).hexdigest()


def _process_bespoke_manim(ds: Dataset) -> Dataset:
    """Convert bespoke-manim rows into instruction/code pairs."""
    def cast(row):
        # prefer detailed question if present; otherwise fall back to title or subject
        instr = row.get("question") or row.get("title") or row.get("subject", "").strip()
        code = (row.get("python_code") or "").strip()
        return {"instruction": instr, "code": code}

    return ds.map(cast, remove_columns=ds.column_names)


PROCESSORS = {
    "_process_bespoke_manim": _process_bespoke_manim,
}


def load_and_normalise() -> Dataset:
    combined: List[Dataset] = []
    for repo, cfg in DATASETS_CONFIG.items():
        print(f"Loading {repo}…")
        ds = load_dataset(repo, split=cfg.get("split", "train"), streaming=False)
        if "processor" in cfg:
            ds = PROCESSORS[cfg["processor"]](ds)
        else:
            ds = ds.rename_columns({cfg["instruction_col"]: "instruction", cfg["code_col"]: "code"})
            keep = [c for c in ds.column_names if c in {"instruction", "code"}]
            ds = ds.remove_columns([c for c in ds.column_names if c not in keep])
        ds = ds.filter(lambda r: r["instruction"] and r["code"])
        ds = ds.add_column("source", [repo] * len(ds))
        combined.append(ds)

    merged = concatenate_datasets(combined)
    # deduplicate
    merged = merged.map(lambda r: {"_hash": _hash_row(r)})
    seen = set()

    def uniq(r):
        h = r["_hash"]
        if h in seen:
            return False
        seen.add(h)
        return True

    merged = merged.filter(uniq)
    merged = merged.remove_columns(["_hash"])
    return merged


def main():
    merged = load_and_normalise()
    print(f"Final extra dataset size: {len(merged):,}")
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    print(f"Saving to {OUTPUT_PATH}")
    merged.to_parquet(str(OUTPUT_PATH))
    print("Done.")


if __name__ == "__main__":
    main() 