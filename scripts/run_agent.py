from __future__ import annotations

import json
import os
from pathlib import Path

from app.agent import investigate
from app.data import dataset_profile, load_dataset


def main() -> None:
    frame, path = load_dataset()
    profile = dataset_profile(frame, path)
    query = os.getenv("AGENT_QUERY", "Investigate this CI/CD pipeline failure")
    log_text = os.getenv("AGENT_LOG_TEXT", "")
    result = investigate(frame, profile, query, log_text or None)
    output = Path("data/agent_result.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"dataset": profile, "investigation": result}, indent=2), encoding="utf-8")
    print(json.dumps({"dataset": profile, "investigation": result}, indent=2))


if __name__ == "__main__":
    main()
