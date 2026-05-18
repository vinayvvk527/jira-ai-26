"""FastAPI app for the requirements-breakdown service."""

from __future__ import annotations

from contextlib import asynccontextmanager

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from anthropic_client import aclose as close_anthropic_client, generate_breakdown
from schemas import APIError, Breakdown, BreakdownRequest


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await close_anthropic_client()


app = FastAPI(
    title="Requirements Planner API",
    description=(
        "Takes BA requirements and returns a structured breakdown of "
        "Stories, Tasks, and likely Bugs to help an Agile team plan work."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

# Wide-open CORS for local dev. In prod, restrict to your frontend origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/health", tags=["meta"])
async def health() -> dict:
    return {"status": "ok", "service": "requirements-planner"}


@app.post(
    "/api/breakdown",
    response_model=Breakdown,
    responses={400: {"model": APIError}, 502: {"model": APIError}},
    tags=["breakdown"],
)
async def breakdown(req: BreakdownRequest) -> Breakdown:
    try:
        return await generate_breakdown(
            project_name=req.project_name,
            requirements=req.requirements,
            extra_context=req.extra_context,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:  # last-resort safety net
        raise HTTPException(status_code=500, detail=f"Unexpected error: {exc}")
