# SEC Filing Intel

SEC filing intelligence — AI summarizer for 10-K, 10-Q, 8-K filings with risk flag detection.

## Problem

SEC filings (10-K, 10-Q, 8-K) are dense legal documents that take hours to read. Investors and analysts need fast, structured summaries with highlighted risk flags.

## Solution

Paste any SEC filing text and get instant structured intelligence:
- **Executive Summary** — concise filing overview
- **Key Risks** — material risk factors identified
- **Financial Highlights** — key metrics and trends
- **Red Flags** — concerning disclosures requiring attention
- **Analyst Notes** — forward-looking observations and context

## Stack

- **Backend**: FastAPI + Anthropic Claude claude-opus-4-6
- **Frontend**: Single-file HTML/JS with Tailwind CSS

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
uvicorn src.api:app --reload
```

Then open http://localhost:8000

## API

`POST /api/parse` — Parse and analyze an SEC filing

```json
{
  "filing_text": "...",
  "filing_type": "10-K"
}
```

Auto-detects filing type if not specified. Returns structured sections.
