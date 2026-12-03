from __future__ import annotations

from pathlib import Path

import kagglehub

HANDLE = "rahuljangir78/ai-driven-cicd-pipeline-logs-dataset"
OUTPUT = Path("data/raw")


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    print(f"Downloading public Kaggle dataset {HANDLE!r} to {OUTPUT} ...")
    try:
        location = kagglehub.dataset_download(HANDLE, output_dir=str(OUTPUT))
    except Exception as exc:
        raise SystemExit(
            "Kaggle's public download failed. This dataset page is public and is listed "
            "under Apache 2.0; if Kaggle changes its access or consent requirements, "
            "the workflow will stop here. No API token is configured. "
            f"Details: {exc}"
        ) from exc
    print(f"Dataset files are available at: {location}")
    csvs = list(OUTPUT.rglob("*.csv"))
    if not csvs:
        raise SystemExit("The Kaggle download completed but contained no CSV files.")


if __name__ == "__main__":
    main()
