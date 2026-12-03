from __future__ import annotations

import re
from typing import Any

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


PATTERNS: list[tuple[str, tuple[str, ...], str]] = [
    ("dependency_or_build", ("dependency", "package", "module not found", "version conflict", "pip install", "npm err"), "Check the dependency lockfile and package registry availability; reproduce the install in a clean environment."),
    ("test_failure", ("assertionerror", "test failed", "tests failed", "pytest", "junit", "unit test"), "Inspect the first failing test and compare the change with the expected behavior; avoid retrying until the failure is understood."),
    ("resource_pressure", ("out of memory", "oom", "memoryerror", "timeout", "timed out", "disk full"), "Check runner memory, disk, and timeout metrics; adjust resources only after confirming the workload increased."),
    ("credentials_or_permissions", ("permission denied", "unauthorized", "forbidden", "access denied", "invalid token", "401", "403"), "Verify the secret or identity and its minimum required permissions; do not print or paste credentials into logs."),
    ("network_or_service", ("connection refused", "connection reset", "service unavailable", "503", "dns", "network is unreachable"), "Check dependency service health and network/DNS configuration, then rerun only after availability is confirmed."),
    ("schema_or_data_quality", ("schema mismatch", "missing column", "null value", "duplicate key", "constraint violation", "invalid schema"), "Compare the incoming schema and data-quality constraints with the last successful run before changing the transformation."),
    ("pipeline_execution_failure", ("task execution failed", "pipeline failed", "workflow failed", "job failed"), "Inspect the earliest failing stage and its detailed runner logs, then compare the failing commit with the last successful run."),
]


def _text(value: Any) -> str:
    return "" if pd.isna(value) else str(value)


def retrieve_incidents(frame: pd.DataFrame | None, log_column: str | None, query: str, limit: int = 3) -> list[dict[str, Any]]:
    if frame is None or not log_column or log_column not in frame.columns:
        return []
    texts = frame[log_column].map(_text)
    valid = texts.str.strip().ne("")
    if not valid.any():
        return []
    corpus = texts[valid].tolist()
    vectorizer = TfidfVectorizer(stop_words="english", max_features=20000, ngram_range=(1, 2))
    try:
        matrix = vectorizer.fit_transform(corpus + [query])
        scores = cosine_similarity(matrix[-1], matrix[:-1]).ravel()
    except ValueError:
        return []
    ranked = scores.argsort()[::-1][:limit]
    indices = texts[valid].index.tolist()
    label_column = next((c for c in ("status", "label", "failure_type", "error_type", "category", "root_cause", "failure_reason") if c in frame.columns), None)
    results = []
    for rank in ranked:
        if scores[rank] <= 0:
            continue
        row = frame.loc[indices[int(rank)]]
        results.append({
            "similarity": round(float(scores[rank]), 3),
            "log_excerpt": _text(row[log_column])[:500],
            "label": _text(row[label_column])[:120] if label_column else None,
        })
    return results


def diagnose(text: str) -> dict[str, str]:
    lower = text.lower()
    for category, terms, recommendation in PATTERNS:
        matched = [term for term in terms if re.search(re.escape(term), lower)]
        if matched:
            return {
                "category": category,
                "evidence": ", ".join(matched[:4]),
                "recommendation": recommendation,
                "confidence": "medium",
            }
    return {
        "category": "unclassified",
        "evidence": "No known failure signature matched the supplied text.",
        "recommendation": "Inspect the earliest error and surrounding log lines, then add a reviewed signature if this is a recurring incident.",
        "confidence": "low",
    }


def investigate(frame: pd.DataFrame | None, profile: dict[str, Any], query: str, log_text: str | None) -> dict[str, Any]:
    search_text = " ".join(part for part in (query, log_text or "") if part).strip()
    finding = diagnose(search_text)
    incidents = retrieve_incidents(frame, profile.get("log_column"), search_text)
    return {
        "summary": f"Likely category: {finding['category']}. Confidence: {finding['confidence']}.",
        "category": finding["category"],
        "evidence": finding["evidence"],
        "recommendation": finding["recommendation"],
        "similar_incidents": incidents,
        "retrieval_status": "historical Kaggle rows retrieved" if incidents else "no similar dataset rows available",
        "human_approval_required": True,
        "execution_performed": False,
        "notice": "Recommendation only. No pipeline action was executed.",
    }
