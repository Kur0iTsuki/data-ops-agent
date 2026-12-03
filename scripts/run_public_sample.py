from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from app.data import dataset_profile, load_dataset

API_URL = os.getenv("AGENT_API_URL", "http://127.0.0.1:8000")


def main() -> None:
    frame, path = load_dataset()
    if frame is None or frame.empty:
        raise SystemExit("No Kaggle CSV rows found. Check the dataset download step.")

    profile = dataset_profile(frame, path)
    log_column = profile.get("log_column")
    if not log_column:
        raise SystemExit(f"No log-text field detected in dataset columns: {profile['columns']}")

    usable = frame[log_column].dropna().astype(str)
    usable = usable[usable.str.strip().ne("")]
    if usable.empty:
        raise SystemExit(f"The detected field {log_column!r} contains no non-empty values.")

    # Use the downloaded Kaggle row as input, calling the running FastAPI service.
    payload = json.dumps({
        "query": "Investigate one historical pipeline failure from the Kaggle dataset",
        "log_text": usable.iloc[0],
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
        f"- Category: `{result['category']}`",
        f"- Confidence: `{result['summary'].rsplit(' ', 1)[-1].rstrip('.')}`",
        f"- Similar historical rows retrieved: {len(result['similar_incidents'])}",
        f"- Recommendation: {result['recommendation']}",
        "",
        "The API was called with a public Kaggle sample. Raw log text was not added to the summary.",
    ]
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as output:
        output.write("\n".join(lines) + "\n")
    print(f"API investigation completed. Category: {result['category']}; related rows: {len(result['similar_incidents'])}.")


if __name__ == "__main__":
    main()
