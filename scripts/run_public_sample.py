from __future__ import annotations

import json
import os
import sys
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

# Running a file from scripts/ puts that folder first on sys.path. Add the repo
# root so the smoke script can import the app package in GitHub Actions.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.data import dataset_profile, load_dataset

API_URL = os.getenv("AGENT_API_URL", "http://127.0.0.1:8000")
FAILURE_STATUSES = {"failed", "failure", "error"}


def _summary_text(value: object, limit: int = 500) -> str:
    return escape(" ".join(str(value).split())[:limit])


def main() -> None:
    frame, path = load_dataset()
    if frame is None or frame.empty:
        raise SystemExit("No Kaggle CSV rows found. Check the dataset download step.")

    profile = dataset_profile(frame, path)
    log_column = profile.get("log_column")
    if not log_column:
        raise SystemExit(f"No log-text field detected in dataset columns: {profile['columns']}")

    usable = frame[log_column].fillna("").astype(str)
    usable = usable[usable.str.strip().ne("")]
    if usable.empty:
        raise SystemExit(f"The detected field {log_column!r} contains no non-empty values.")

    # Prefer a failed run so the smoke workflow tests diagnosis, not only data loading.
    row = None
    if "status" in frame.columns:
        failed = frame.loc[frame["status"].fillna("").astype(str).str.strip().str.lower().isin(FAILURE_STATUSES)]
        if not failed.empty and str(failed.iloc[0][log_column]).strip():
            row = failed.iloc[0]
    if row is None:
        row = frame.loc[usable.index[0]]

    fields = ("status", "stage_name", "job_name", "task_name", log_column, "environment", "branch")
    log_text = " | ".join(
        f"{field}={row[field]}" for field in fields
        if field in frame.columns and str(row[field]).strip() and str(row[field]).lower() != "nan"
    )

    payload = json.dumps({
        "query": "Investigate this failed historical CI/CD pipeline execution",
        "log_text": log_text,
    }).encode("utf-8")
    request = Request(
        f"{API_URL}/agent/investigate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=240) as response:
        result = json.loads(response.read().decode("utf-8"))

    recommendation = _summary_text(result["recommendation"])
    cause = _summary_text(result.get("likely_cause", "Not returned"))
    lines = [
        "## Data Ops Agent: Kaggle sample run",
        "",
        f"- Dataset rows loaded: {profile['rows']}",
        f"- Log field detected: `{log_column}`",
        f"- Sample status: `{_summary_text(row.get('status', 'unknown'), 40)}`",
        f"- Agent backend: `{_summary_text(result.get('agent_mode', 'unknown'), 60)}`",
        f"- Category: `{_summary_text(result['category'], 80)}`",
        f"- Confidence: `{_summary_text(result['summary'].rsplit(' ', 1)[-1].rstrip('.'), 20)}`",
        f"- Similar historical rows retrieved: {len(result['similar_incidents'])}",
        f"- Likely cause: {cause}",
        f"- Recommendation: {recommendation}",
        "",
        "The API analyzed one Kaggle sample. Raw log text was not added to the summary.",
    ]
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as output:
        output.write("\n".join(lines) + "\n")
    print(f"Investigation completed with {result.get('agent_mode', 'unknown')}.")


if __name__ == "__main__":
    main()
