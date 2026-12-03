# Data Ops Agent

A data-operations agent that investigates CI/CD pipeline failures using a public Kaggle dataset. It retrieves similar historical incidents, explains evidence, and recommends a next step. It never executes recovery actions.

## What it does

- Downloads a public Kaggle dataset of CI/CD failure logs into `data/raw/`.
- Discovers the dataset schema and log-text field.
- Retrieves similar incidents and applies transparent failure-pattern rules.
- Serves investigations through a FastAPI service.
- Runs a real API investigation against a Kaggle sample in GitHub Actions.
- Requires human review for any operational action; this version only recommends.

This is an analysis aid, not a production incident responder. The Kaggle dataset is not a live feed from an organization's pipelines. Its provenance and suitability as production ground truth should be checked with the publisher.

## Kaggle dataset

Source: [CI/CD Pipeline Failure Logs Dataset for AIOps](https://www.kaggle.com/datasets/mirzayasirabdullah07/cicd-pipeline-failure-logs-dataset-for-aiops).

Review the publisher's current terms and license before downloading or redistributing the data. The dataset itself is not stored in this repository.

## Run on GitHub

The workflow starts automatically when relevant project files are pushed to `main`, and can also be started manually:

1. Open the repository's **Actions** tab.
2. Select **Run Data Ops Agent on Kaggle Sample**.
3. For a manual run, click **Run workflow**.
4. Open the run's **Summary** to see whether the API loaded the Kaggle row, the diagnosis, its recommendation, and how many similar records it retrieved.

The job downloads the dataset, starts FastAPI on a temporary GitHub-hosted runner, sends one record from the Kaggle CSV through `POST /agent/investigate`, and shuts down when finished. It does not accept pasted user logs. Raw log text is not printed in the Actions summary. This verifies a run on GitHub, but it does not host a continuously available API.

If Kaggle requires authentication or consent for the download, first accept the dataset terms on Kaggle and add a repository Actions secret named `KAGGLE_API_TOKEN` under **Settings → Secrets and variables → Actions**. Keep the token out of source control.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python scripts/download_kaggle.py
uvicorn app.main:app --reload
```

Open [http://localhost:8000/docs](http://localhost:8000/docs).

Example request:

```bash
curl -X POST http://localhost:8000/agent/investigate \
  -H 'Content-Type: application/json' \
  -d '{"query":"Why did the pipeline fail?","log_text":"ERROR: dependency installation failed: package version conflict"}'
```

Useful endpoints:

- `GET /health` — service and dataset availability.
- `GET /data/summary` — loaded file, row count, columns, and candidate log/label fields.
- `POST /agent/investigate` — diagnosis, evidence, recommendation, and approval requirement.

## Run with Docker

```bash
docker compose up --build
```

Place the Kaggle CSV under `data/raw/` first. Compose mounts that directory read-only.

## Design and safety

The agent can inspect dataset metadata, retrieve similar incidents, and classify common failure patterns. It cannot access a shell, cloud account, GitHub Actions controls, or production credentials. It cannot rerun jobs, edit configuration, or roll back deployments.

If automatic field detection misses the log field, set `LOG_COLUMN`; set `LABEL_COLUMN` to a label field if useful. See `.env.example`.

## Repository contents

- `app/agent.py` — retrieval and diagnosis logic.
- `app/data.py` — schema-tolerant CSV discovery.
- `app/main.py` — API.
- `scripts/download_kaggle.py` — KaggleHub download.
- `scripts/run_public_sample.py` — sanitized API smoke run with a Kaggle row.
- `Dockerfile`, `docker-compose.yml` — container setup.
- `.github/workflows/ci.yml` — dependency and syntax checks.
- `.github/workflows/run-agent.yml` — Kaggle sample API run.

## Attribution

Dataset: [CI/CD Pipeline Failure Logs Dataset for AIOps](https://www.kaggle.com/datasets/mirzayasirabdullah07/cicd-pipeline-failure-logs-dataset-for-aiops), by its Kaggle publisher. Check Kaggle for the current license and attribution requirements; this repository does not claim ownership of the dataset.
