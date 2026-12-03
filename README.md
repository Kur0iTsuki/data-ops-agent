# Data Ops Agent

A data-operations agent that investigates CI/CD pipeline failures using a Kaggle-hosted dataset. It retrieves similar historical incidents, explains evidence, and recommends a next step. It never executes recovery actions.

## What it does

- Downloads a public Kaggle dataset of CI/CD pipeline records into `data/raw/`.
- Discovers the dataset schema and log-text field.
- Retrieves similar incidents and applies transparent failure-pattern rules.
- Serves investigations through a FastAPI service.
- Runs a real API investigation against a failed Kaggle sample in GitHub Actions.
- Requires human review for any operational action; this version only recommends.

This is an analysis aid, not a production incident responder. The dataset contains simulated records, not a live feed from an organization's pipelines or verified production incidents. Use it to exercise the workflow and agent behavior, not as production ground truth.

## Kaggle dataset

Source: [AI-Driven CI/CD Pipeline Logs Dataset](https://www.kaggle.com/datasets/rahuljangir78/ai-driven-cicd-pipeline-logs-dataset).

The dataset publisher describes 800 simulated pipeline executions with status, stage, job, task, message, commit, branch, and user fields. The Kaggle page lists an Apache 2.0 license. The dataset itself is not stored in this repository. Review Kaggle's current dataset page and license before redistribution.

## Run on GitHub

The workflow starts automatically when relevant project files are pushed to `main`, and can also be started manually:

1. Open the repository's **Actions** tab.
2. Select **Run Data Ops Agent on Kaggle Sample**.
3. For a manual run, click **Run workflow**.
4. Open the run's **Summary** to see row counts, the sample status, diagnosis, recommendation, and number of similar records retrieved.

The job downloads the public Kaggle dataset without a configured API token, starts FastAPI on a temporary GitHub-hosted runner, selects one failed record, sends its structured fields through `POST /agent/investigate`, and shuts down when finished. Raw record text is not printed in the Actions summary. This verifies a run on GitHub, but it does not host a continuously available API.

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
curl -X POST http://localhost:8000/agent/investigate \\
  -H 'Content-Type: application/json' \\
  -d '{"query":"Why did the pipeline fail?","log_text":"status=failed | message=Task execution failed."}'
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
- `scripts/run_public_sample.py` — sanitized API smoke run with a failed Kaggle row.
- `Dockerfile`, `docker-compose.yml` — container setup.
- `.github/workflows/ci.yml` — dependency and syntax checks.
- `.github/workflows/run-agent.yml` — Kaggle sample API run.

## Attribution

Dataset: [AI-Driven CI/CD Pipeline Logs Dataset](https://www.kaggle.com/datasets/rahuljangir78/ai-driven-cicd-pipeline-logs-dataset), by its Kaggle publisher. The Kaggle page lists Apache 2.0; check the current license and attribution terms before redistributing the dataset. This repository does not claim ownership of the dataset.
