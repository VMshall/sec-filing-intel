"""
FastAPI application for SEC Filing Intel.
Serves the frontend and exposes filing parsing API.
"""

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator

from .parser import parse_filing

app = FastAPI(
    title="SEC Filing Intel API",
    description="AI summarizer for 10-K, 10-Q, 8-K filings with risk flag detection",
    version="1.0.0"
)

frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")


class FilingRequest(BaseModel):
    filing_text: str
    filing_type: Literal["10-K", "10-Q", "8-K", "auto"] = "auto"

    @field_validator("filing_text")
    @classmethod
    def text_must_not_be_empty(cls, v: str) -> str:
        if not v or len(v.strip()) < 100:
            raise ValueError("Filing text must be at least 100 characters")
        return v.strip()


class RiskItem(BaseModel):
    risk: str
    description: str
    severity: str


class FinancialHighlight(BaseModel):
    metric: str
    value: str
    change: str
    context: str


class RedFlag(BaseModel):
    flag: str
    description: str
    severity: str


class FilingResponse(BaseModel):
    filing_type: str
    executive_summary: str
    key_risks: list[RiskItem]
    financial_highlights: list[FinancialHighlight]
    red_flags: list[RedFlag]
    analyst_notes: list[str]
    overall_sentiment: str


@app.get("/")
async def serve_frontend():
    index_path = frontend_dir / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "SEC Filing Intel API running. Frontend not found."}


@app.post("/api/parse", response_model=FilingResponse)
async def parse_sec_filing(request: FilingRequest):
    """
    Parse and analyze an SEC filing (10-K, 10-Q, or 8-K).
    Auto-detects filing type if not specified.
    """
    try:
        filing_type = None if request.filing_type == "auto" else request.filing_type
        result = parse_filing(request.filing_text, filing_type)
        return FilingResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Parsing failed: {str(e)}")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "sec-filing-intel"}
