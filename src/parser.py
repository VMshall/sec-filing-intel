"""
SEC filing parser and intelligence extractor using Claude.
Handles 10-K, 10-Q, and 8-K filings with automatic type detection.
"""

import json
import os
import re
from typing import Any

import anthropic
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

FILING_SYSTEM_PROMPT = """You are an expert SEC filing analyst with deep knowledge of financial reporting,
GAAP/IFRS accounting standards, and securities law. You analyze 10-K annual reports,
10-Q quarterly reports, and 8-K current event reports.

Your analysis is precise, objective, and focused on material information that matters
to investors. You identify both positive developments and red flags with equal rigor.
You understand financial statement nuances: off-balance-sheet items, aggressive revenue
recognition, goodwill impairment risks, covenant violations, related-party transactions,
and going-concern language."""

FILING_TYPE_PATTERNS = {
    "10-K": [
        r"annual report",
        r"form 10-k",
        r"10-k",
        r"fiscal year ended",
        r"annual period",
    ],
    "10-Q": [
        r"quarterly report",
        r"form 10-q",
        r"10-q",
        r"quarter ended",
        r"three months ended",
        r"nine months ended",
    ],
    "8-K": [
        r"current report",
        r"form 8-k",
        r"8-k",
        r"item \d+\.\d+",
        r"pursuant to section 13",
    ]
}


def detect_filing_type(text: str) -> str:
    """Auto-detect SEC filing type from text content."""
    text_lower = text[:5000].lower()

    scores = {}
    for filing_type, patterns in FILING_TYPE_PATTERNS.items():
        score = sum(1 for p in patterns if re.search(p, text_lower))
        scores[filing_type] = score

    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] > 0 else "10-K"


def parse_filing(filing_text: str, filing_type: str | None = None) -> dict[str, Any]:
    """
    Parse and analyze an SEC filing.

    Args:
        filing_text: Raw SEC filing text content
        filing_type: Override for filing type ('10-K', '10-Q', '8-K')
                     Auto-detected if not provided

    Returns:
        Structured filing analysis with summary, risks, financials, red flags, notes
    """
    if not filing_text or len(filing_text.strip()) < 100:
        raise ValueError("Filing text is too short for meaningful analysis")

    # Auto-detect if not provided
    detected_type = filing_type or detect_filing_type(filing_text)

    # Truncate very long filings to avoid token limits while preserving key sections
    max_chars = 15000
    if len(filing_text) > max_chars:
        # Keep beginning and end (often most important)
        half = max_chars // 2
        filing_text = filing_text[:half] + "\n\n[...MIDDLE SECTION TRUNCATED...]\n\n" + filing_text[-half:]

    type_context = {
        "10-K": "This is an annual 10-K report covering full fiscal year performance, strategy, risks, and audited financials.",
        "10-Q": "This is a quarterly 10-Q report covering interim period results, updated risk factors, and unaudited financials.",
        "8-K": "This is a current report 8-K disclosing a material event. Focus on the nature of the event and its implications."
    }

    prompt = f"""Analyze this {detected_type} SEC filing and extract structured intelligence.

Filing Type: {detected_type}
Context: {type_context.get(detected_type, '')}

FILING TEXT:
{filing_text}

Return ONLY valid JSON with this exact structure:
{{
  "filing_type": "{detected_type}",
  "executive_summary": "string - 3-5 sentence overview of what this filing covers and the company's status",
  "key_risks": [
    {{
      "risk": "string - risk factor title",
      "description": "string - 1-2 sentence explanation",
      "severity": "string - one of: low, medium, high, critical"
    }}
  ],
  "financial_highlights": [
    {{
      "metric": "string - metric name (e.g., Revenue, Net Income, EPS)",
      "value": "string - value with units",
      "change": "string - YoY or QoQ change if available (e.g., '+12% YoY')",
      "context": "string - brief interpretation"
    }}
  ],
  "red_flags": [
    {{
      "flag": "string - red flag title",
      "description": "string - specific language or data point from the filing",
      "severity": "string - one of: caution, warning, critical"
    }}
  ],
  "analyst_notes": [
    "string - forward-looking observations, strategic context, or investor implications"
  ],
  "overall_sentiment": "string - one of: positive, neutral, cautious, negative"
}}

Be thorough. If no red flags exist, return an empty array. Extract real data points from the text."""

    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=3000,
        system=FILING_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}]
    )

    response_text = message.content[0].text.strip()
    if response_text.startswith("```"):
        lines = response_text.split("\n")
        response_text = "\n".join(lines[1:-1])

    result = json.loads(response_text)

    # Normalize structure
    return {
        "filing_type": result.get("filing_type", detected_type),
        "executive_summary": result.get("executive_summary", ""),
        "key_risks": [
            {
                "risk": r.get("risk", ""),
                "description": r.get("description", ""),
                "severity": r.get("severity", "medium")
            }
            for r in result.get("key_risks", [])
        ],
        "financial_highlights": [
            {
                "metric": f.get("metric", ""),
                "value": f.get("value", ""),
                "change": f.get("change", "N/A"),
                "context": f.get("context", "")
            }
            for f in result.get("financial_highlights", [])
        ],
        "red_flags": [
            {
                "flag": f.get("flag", ""),
                "description": f.get("description", ""),
                "severity": f.get("severity", "caution")
            }
            for f in result.get("red_flags", [])
        ],
        "analyst_notes": result.get("analyst_notes", []),
        "overall_sentiment": result.get("overall_sentiment", "neutral")
    }
