"""Async Anthropic Messages client that returns a structured Breakdown.

Uses Anthropic's tool-use feature to force JSON output that matches our
Pydantic schema, so we get reliable structured data without prompt-parsing
gymnastics.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

import httpx
from dotenv import load_dotenv

from schemas import Breakdown

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_DEFAULT_MODEL", "claude-sonnet-4-5")
ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"

if not ANTHROPIC_API_KEY:
    raise RuntimeError("ANTHROPIC_API_KEY must be set in the environment (.env).")

# JSON schema fed to Claude via tool-use so we get strict structured output.
_BREAKDOWN_TOOL: Dict[str, Any] = {
    "name": "output_breakdown",
    "description": (
        "Emit the structured breakdown of the BA requirement into stories, "
        "tasks, and likely bugs/edge cases. Always call this tool exactly once."
    ),
    "input_schema": {
        "type": "object",
        "required": ["project_name", "summary", "stories", "tasks", "bugs"],
        "properties": {
            "project_name": {"type": "string"},
            "summary": {
                "type": "string",
                "description": "One-paragraph summary of what's being built.",
            },
            "stories": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "required": [
                        "id", "title", "description",
                        "acceptance_criteria", "story_points",
                    ],
                    "properties": {
                        "id": {"type": "string", "description": "e.g. STORY-1"},
                        "title": {"type": "string"},
                        "description": {"type": "string"},
                        "acceptance_criteria": {
                            "type": "array", "items": {"type": "string"},
                        },
                        "story_points": {
                            "type": "integer", "enum": [1, 2, 3, 5, 8, 13, 21],
                        },
                    },
                },
            },
            "tasks": {
                "type": "array",
                "minItems": 4,
                "items": {
                    "type": "object",
                    "required": [
                        "id", "title", "description",
                        "assignee_type", "estimate_hours",
                    ],
                    "properties": {
                        "id": {"type": "string", "description": "e.g. TASK-1"},
                        "title": {"type": "string"},
                        "description": {"type": "string"},
                        "assignee_type": {
                            "type": "string",
                            "enum": ["dev", "qa", "design", "devops"],
                        },
                        "parent_story_id": {"type": "string"},
                        "estimate_hours": {"type": "number"},
                    },
                },
            },
            "bugs": {
                "type": "array",
                "minItems": 2,
                "items": {
                    "type": "object",
                    "required": [
                        "id", "title", "description", "severity",
                        "steps_to_reproduce", "expected_behavior",
                        "actual_behavior",
                    ],
                    "properties": {
                        "id": {"type": "string", "description": "e.g. BUG-1"},
                        "title": {"type": "string"},
                        "description": {"type": "string"},
                        "severity": {
                            "type": "string",
                            "enum": ["low", "medium", "high", "critical"],
                        },
                        "steps_to_reproduce": {
                            "type": "array", "items": {"type": "string"},
                        },
                        "expected_behavior": {"type": "string"},
                        "actual_behavior": {"type": "string"},
                    },
                },
            },
        },
    },
}

_SYSTEM_PROMPT = """\
You are a senior product manager and tech lead translating business analyst
requirements into a structured backlog for an Agile team (developers, QAs,
designers, devops).

For the requirement you are given, produce ALL THREE of the following. A
response missing tasks or bugs is unusable for the team — do not return empty
arrays for them.

1. SUMMARY — a single-paragraph description of what is being built.

2. STORIES (typically 3-8). Each story:
   - has a clear "As a … I want … so that …" or equivalent description,
   - lists 2-5 concrete acceptance criteria,
   - has a story_points estimate from {1, 2, 3, 5, 8, 13, 21}.

3. TASKS — REQUIRED, minimum 4 in total, typically 2-3 per story.
   Tasks break stories into concrete engineering / QA / design / devops work.
   - Each task has assignee_type ∈ {dev, qa, design, devops}.
   - Each task has an estimate_hours.
   - Tasks SHOULD reference parent_story_id linking back to a story.
   - Include a mix: most tasks are "dev", but include at least one QA task
     (test plan / automation / regression) and consider design/devops tasks
     when relevant (UI mockups, infrastructure, deployment, monitoring).

4. BUGS — REQUIRED, minimum 2, ideally 3-5. These are PROACTIVE: likely
   defects, edge cases, or risky areas the team should test for. NOT bugs
   that already exist.
   - Each bug has a severity ∈ {low, medium, high, critical}.
   - Mix severities; don't make everything "medium".
   - Include concrete steps_to_reproduce and clear expected vs actual.

Be concrete and specific to the requirement. Avoid generic filler like
"write unit tests" or "do code review" — those apply to every project.
Each task and bug should be obviously about THIS requirement.

Always call the `output_breakdown` tool exactly once — do not respond in plain
text. IDs should be STORY-1, STORY-2, TASK-1, …, BUG-1, … in stable order.
"""

# Module-level client kept warm across requests.
_client: Optional[httpx.AsyncClient] = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=10.0, read=120.0, write=30.0, pool=10.0),
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
            headers={
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": ANTHROPIC_VERSION,
                "content-type": "application/json",
            },
        )
    return _client


async def aclose() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


async def generate_breakdown(
    project_name: str,
    requirements: str,
    extra_context: Optional[str] = None,
) -> Breakdown:
    user_parts = [f"PROJECT: {project_name}", "", "REQUIREMENTS:", requirements]
    if extra_context:
        user_parts += ["", "ADDITIONAL CONTEXT:", extra_context]
    user_message = "\n".join(user_parts)

    payload = {
        "model": ANTHROPIC_MODEL,
        "max_tokens": 4096,
        "system": _SYSTEM_PROMPT,
        "tools": [_BREAKDOWN_TOOL],
        "tool_choice": {"type": "tool", "name": "output_breakdown"},
        "messages": [{"role": "user", "content": user_message}],
    }

    client = _get_client()
    resp = await client.post(ANTHROPIC_API_URL, json=payload)
    if resp.status_code >= 400:
        raise RuntimeError(
            f"Anthropic API error {resp.status_code}: {resp.text}"
        )

    data = resp.json()
    # Anthropic returns content as a list of blocks; tool_use block holds input.
    tool_input: Optional[Dict[str, Any]] = None
    for block in data.get("content", []):
        if block.get("type") == "tool_use" and block.get("name") == "output_breakdown":
            tool_input = block.get("input")
            break

    if tool_input is None:
        # Defensive: model didn't call the tool. Show whatever it said instead.
        text_blocks = [
            b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"
        ]
        raise RuntimeError(
            "Anthropic did not return a tool_use block. "
            f"Raw text: {' '.join(text_blocks) or json.dumps(data)[:400]}"
        )

    return Breakdown(**tool_input)
