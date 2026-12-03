from __future__ import annotations

from pathlib import Path

import kagglehub

HANDLE = "mirzayasirabdullah07/cicd-pipeline-failure-logs-dataset-for-aiops"
OUTPUT = Path("data/raw")


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    print(f"Downloading Kaggle dataset {HANDLE!r} to {OUTPUT} ...")
    try:
        location = kagglehub.dataset_download(HANDLE, output_dir=str(OUTPUT))
    except Exception as exc:
        raise SystemExit(
            "Kaggle download failed. Confirm dataset access/terms and configure KaggleHub "
            "authentication as documented at https://github.com/Kaggle/kagglehub. "
            f"Details: {exc}"
        ) from exc
    print(f"Dataset files are available at: {location}")
    csvs = list(OUTPUT.rglob("*.csv"))
    if not csvs:
        print("No CSV was found automatically; place a CSV in data/raw or set DATA_PATH.")


if __name__ == "__main__":
    main()
