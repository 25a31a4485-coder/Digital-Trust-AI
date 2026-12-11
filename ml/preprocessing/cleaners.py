"""Reusable dataset cleaning, deduplication, label validation, and compute device inspection."""

import re
from typing import Any, Dict, Iterable, Optional, Set

import pandas as pd


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def clean_text_dataframe(
    df: pd.DataFrame,
    text_col: str,
    label_col: str,
    valid_labels: Optional[Set[Any]] = None,
    min_chars: int = 5,
) -> Dict[str, Any]:
    """Clean missing rows, normalize whitespace, deduplicate exact texts, and validate labels."""
    initial_rows = int(len(df))
    cleaned = df.dropna(subset=[text_col, label_col]).copy()
    cleaned[text_col] = cleaned[text_col].astype(str).map(normalize_text)
    cleaned = cleaned[cleaned[text_col].str.len() >= min_chars]

    if valid_labels is not None:
        cleaned = cleaned[cleaned[label_col].isin(valid_labels)]

    before_dedup = int(len(cleaned))
    cleaned = cleaned.drop_duplicates(subset=[text_col]).reset_index(drop=True)
    duplicates_removed = before_dedup - int(len(cleaned))

    return {
        "df": cleaned,
        "initial_rows": initial_rows,
        "valid_rows": int(len(cleaned)),
        "duplicates_removed": duplicates_removed,
    }


def compute_hardware_profile() -> Dict[str, Any]:
    """Detect whether CUDA GPU acceleration is available or CPU training will be used."""
    try:
        import torch

        cuda_ok = bool(torch.cuda.is_available())
        device_name = torch.cuda.get_device_name(0) if cuda_ok else "CPU"
        return {"device": "cuda" if cuda_ok else "cpu", "cuda_available": cuda_ok, "device_name": device_name}
    except Exception:
        return {"device": "cpu", "cuda_available": False, "device_name": "CPU"}
