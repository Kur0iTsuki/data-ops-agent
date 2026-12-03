from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from urllib.request import Request, urlopen

# Running a file from scripts/ puts that folder first on sys.path. Add the repo
# root so the smoke script can import the app package in GitHub Actions.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.data import dataset_profile, load_dataset

API_URL = os.getenv("AGENT_API_URL", "http://127.0.0.1:8000")
FAILURE_STATUSES = {"failed", "failure", "error"}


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
    with urlopen(request, timeout=180) as response:
        result = json.loads(response.read().decode("utf-8"))

    lines = [
        "## Data Ops Agent: Kaggle sample run",
        "",
        f"- Dataset rows loaded: {profile['rows']}",
        f"- Log field detected: `{log_column}`",
        f"- Sample status: `{str(row.get('status', 'unknown'))}`",
        f"- Category: `{result['category']}`",
        f"- Confidence: `{result['summary'].rsplit(' ', 1)[-1].rstrip('.')}`",
        f"- Similar historical rows retrieved: {len(result['similar_incidents'])}",
        f"- Recommendation: {result['recommendation']}",
        "",
        "The API analyzed one Kaggle sample. Raw log text was not added to the summary.",
    ]
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as output:
        output.write("\n".join(lines) + "\n")
    print(f"API investigation completed. Category: {result['category']}; related rows: {len(result['similar_incidents'])}.")


if __name__ == "__main__":
    main()
