from __future__ import annotations

import json
import os
from pathlib import Path

from app.agent import investigate
from app.data import dataset_profile, load_dataset


def main() -> None:
    frame, path = load_dataset()
    if frame is None or frame.empty:
        raise SystemExit("No Kaggle CSV rows found. Check the preceding download step.")

    profile = dataset_profile(frame, path)
    log_column = profile.get("log_column")
    if not log_column:
        raise SystemExit(
            "The CSV was downloaded, but no log-text column was detected. "
            "Set LOG_COLUMN in app/data.py to the dataset's log field and rerun."
        )

    usable = frame[log_column].dropna().astype(str)
    usable = usable[usable.str.strip().ne("")]
    if usable.empty:
        raise SystemExit(f"The detected log column {log_column!r} contains no non-empty values.")

    sample = usable.iloc[0]
    result = investigate(
        frame,
        profile,
        "Investigate one historical pipeline failure from the Kaggle dataset",
        sample,
    )

    # Keep raw dataset logs out of the Actions summary.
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
        "This run analyzed a public Kaggle dataset sample. Raw log text was not added to this summary.",
    ]
    summary = Path(os.environ["GITHUB_STEP_SUMMARY"])
    with summary.open("a", encoding="utf-8") as output:
        output.write("\n".join(lines) + "\n")
    print(f"Investigation completed. Category: {result['category']}; related rows: {len(result['similar_incidents'])}.")


if __name__ == "__main__":
    main()
