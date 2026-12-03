from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.agent import CopilotUnavailable, investigate
from app.data import dataset_profile, load_dataset


class InvestigationRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    log_text: str | None = Field(default=None, max_length=20000)


state: dict[str, Any] = {"frame": None, "profile": dataset_profile(None, None)}


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        frame, path = load_dataset()
        state["frame"] = frame
        state["profile"] = dataset_profile(frame, path)
    except RuntimeError as exc:
        state["load_error"] = str(exc)
    yield


app = FastAPI(
    title="Data Ops Agent",
    description="Investigate CI/CD failures using Kaggle retrieval and GitHub Copilot analysis. Recommendations require human review; the agent cannot execute recovery actions.",
    version="0.2.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "dataset_available": state["profile"]["available"]}


@app.get("/data/summary")
def data_summary() -> dict[str, Any]:
    return {**state["profile"], "load_error": state.get("load_error")}


@app.post("/agent/investigate")
def investigate_pipeline(request: InvestigationRequest) -> dict[str, Any]:
    if state.get("load_error"):
        raise HTTPException(status_code=500, detail="The dataset could not be loaded.")
    try:
        return investigate(state["frame"], state["profile"], request.query, request.log_text)
    except CopilotUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=500, detail="The agent configuration is invalid.") from exc
