from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pandas as pd

RAW_DIR = Path(os.getenv("DATA_DIR", "data/raw"))
DATA_PATH = os.getenv("DATA_PATH")


def _choose_column(columns: list[str], explicit: str | None, candidates: tuple[str, ...]) -> str | None:
    if explicit and explicit in columns:
        return explicit
    by_normalized = {c.strip().lower().replace(" ", "_"): c for c in columns}
    for candidate in candidates:
        if candidate in by_normalized:
            return by_normalized[candidate]
    keywords = ("log", "error", "failure", "traceback", "message", "description")
    return next(
        (column for normalized, column in by_normalized.items() if any(word in normalized for word in keywords)),
        None,
    )


def load_dataset() -> tuple[pd.DataFrame | None, str | None]:
    """Load a Kaggle CSV; returns (frame, selected file)."""
    requested = Path(DATA_PATH) if DATA_PATH else None
    candidates = [requested] if requested and requested.is_file() else sorted(RAW_DIR.rglob("*.csv"))
    if not candidates:
        return None, None
    path = candidates[0]
    try:
        return pd.read_csv(path, low_memory=False), str(path)
    except Exception as exc:
        raise RuntimeError(f"Could not read dataset CSV at {path}: {exc}") from exc


def dataset_profile(frame: pd.DataFrame | None, path: str | None) -> dict[str, Any]:
    if frame is None:
        return {"available": False, "path": None, "rows": 0, "columns": [], "log_column": None, "label_column": None}
    columns = [str(c) for c in frame.columns]
    log_column = _choose_column(
        columns, os.getenv("LOG_COLUMN"),
        ("log", "logs", "log_message", "error_log", "error_logs", "failure_log", "build_log", "log_text", "log_content", "error_message", "failure_message", "message", "error", "text", "traceback", "description"),
    )
    label_column = _choose_column(
        columns, os.getenv("LABEL_COLUMN"),
        ("status", "label", "failure_type", "error_type", "category", "root_cause", "failure_reason"),
    )
    return {
        "available": True,
        "path": path,
        "rows": int(len(frame)),
        "columns": columns,
        "log_column": log_column,
        "label_column": label_column,
    }
