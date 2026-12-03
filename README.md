# Data Ops Agent

A small, practical data-operations agent that investigates CI/CD pipeline failures using a real Kaggle failure-log dataset. It retrieves similar historical incidents, explains the evidence it found, and recommends a next step. It never executes recovery actions.

## What it does

- Downloads a public Kaggle dataset of CI/CD pipeline failure logs into `data/raw/`.
- Inspects the available columns and failure examples rather than assuming a fixed CSV schema.
- Uses a small tool-using agent to retrieve similar incidents and classify common failure patterns.
- Serves investigations and dataset status through a FastAPI service.
- Can run a sample investigation on GitHub Actions using the Kaggle data.
- Requires a human to approve any operational action; this initial version only produces recommendations.

This is an analysis aid, not a production incident responder. Kaggle data is historical dataset material and does not provide live access to any organization's pipelines.

## Kaggle dataset

Source: [CI/CD Pipeline Failure Logs Dataset for AIOps](https://www.kaggle.com/datasets/mirzayasirabdullah07/cicd-pipeline-failure-logs-dataset-for-aiops)

The dataset is hosted and licensed by its Kaggle publisher. Review the dataset page and comply with its current terms and license before downloading or redistributing it. The data is not committed to this repository.

### Run the agent on GitHub

No local installation is needed for a sample run:

1. Open the repository's **Actions** tab.
2. Select **Run Data Ops Agent on Kaggle Sample**.
3. Click **Run workflow**.
4. Open the completed run and view its **Summary** for the detected failure category, recommendation, and number of similar incidents retrieved.

The workflow runs on a temporary GitHub-hosted runner and analyzes one row from the public Kaggle dataset. It does not accept pasted logs and it does not publish raw log text in the summary. The runner shuts down after the job finishes; this does not host a continuously available API.

Before running, make sure you can access the dataset and have accepted any terms on Kaggle. If Kaggle requires authentication, add a repository Actions secret named `KAGGLE_API_TOKEN` with your Kaggle token under **Settings → Secrets and variables → Actions**. Never commit the token to the repository.

### Download locally

To download the dataset on your own machine:

1. Sign in to Kaggle and ensure you can access the dataset and accept any displayed terms.
2. Configure Kaggle authentication as described by [KaggleHub](https://github.com/Kaggle/kagglehub). Keep tokens out of source control.
3. Install dependencies and download:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python scripts/download_kaggle.py
```

The download script uses the official KaggleHub `dataset_download` API and stores files under `data/raw/`. You can alternatively download the dataset from Kaggle yourself and place its CSV file there.

## Run locally

```bash
uvicorn app.main:app --reload
``

Open [http://localhost:8000/docs](http://localhost:8000/docs).

Example request:

```bash
curl -X POST http://localhost:8000/agent/investigate \
  -H 'Content-Type: application/json' \
  -d '{"query":"Why did the pipeline fail?","log_text":"ERROR: dependency installation failed: package version conflict"}'
```

Use `query` to ask about a failure and optionally include `log_text`. If the dataset is installed, the agent retrieves related rows as evidence. Without it, the direct log diagnosis still works and the response says that historical retrieval is unavailable.

Useful endpoints:

- `GET /health` — service and dataset availability.
- `GET /data/summary` — loaded file, row count, columns, and candidate log/label fields.
- `POST /agent/investigate` — diagnosis, evidence, recommended next step, and approval requirement.

## Run with Docker

```bash
docker compose up --build
```

Put the Kaggle data in `data/raw/` before starting the container. The Compose service mounts that directory read-only.

## Design and safety

The agent's tools are deliberately narrow: inspect the dataset, retrieve similar incidents, and classify common log patterns. It does not have shell, cloud, GitHub Actions, or production credentials. It cannot rerun a pipeline, edit configuration, or roll back a deployment. Recommendations are based on retrieved text and transparent rules, and require human review.

The dataset schema is discovered from the CSV. If the log text is in a column with an unusual name, set `LOG_COLUMN`; set `LABEL_COLUMN` to a label field if useful. See `.env.example`.

## Repository contents

- `app/agent.py` — diagnosis flow, bounded tools, retrieval, and rule-based explanation.
- `app/data.py` — CSV discovery and schema-tolerant loading.
- `app/main.py` — API.
- `scripts/download_kaggle.py` — KaggleHub download.
- `scripts/run_public_sample.py` — sanitized sample analysis for GitHub Actions.
- `Dockerfile`, `docker-compose.yml` — container deployment.
- `.github/workflows/ci.yml` — dependency and syntax checks on pushes and pull requests.
- `.github/workflows/run-agent.yml` — manually started Kaggle sample run.

## Attribution

Dataset: [CI/CD Pipeline Failure Logs Dataset for AIOps](https://www.kaggle.com/datasets/mirzayasirabdullah07/cicd-pipeline-failure-logs-dataset-for-aiops), by its Kaggle publisher. Please check the Kaggle dataset page for current license and attribution requirements. This repository does not claim ownership of that dataset.
