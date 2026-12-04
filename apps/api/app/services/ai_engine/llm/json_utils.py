"""Robust extraction of a JSON object from an LLM text answer."""
from __future__ import annotations

import json
import re
from typing import Any

from ..errors import LLMOutputError

_FENCE_RE = re.compile(r"^\s*```(?:json|JSON)?\s*(.*?)\s*```\s*$", re.DOTALL)


def extract_json_object(text: str) -> dict[str, Any]:
    """Parse ``text`` into a dict.

    Accepts raw JSON, JSON wrapped in a markdown fence, or JSON surrounded by
    prose. Raises :class:`LLMOutputError` when no JSON *object* can be found.
    """
    if not isinstance(text, str) or not text.strip():
        raise LLMOutputError("empty LLM answer")
    candidate = text.strip()
    fence = _FENCE_RE.match(candidate)
    if fence:
        candidate = fence.group(1).strip()
    parsed = _try_load(candidate)
    if parsed is None:
        parsed = _scan_first_object(candidate)
    if not isinstance(parsed, dict):
        raise LLMOutputError("LLM answer does not contain a JSON object")
    return parsed


def _try_load(candidate: str) -> Any:
    try:
        return json.loads(candidate)
    except (ValueError, TypeError):
        return None


def _scan_first_object(text: str) -> dict[str, Any] | None:
    """Find the first balanced {...} block (string/escape aware) that parses."""
    start = text.find("{")
    while start != -1:
        depth = 0
        in_string = False
        escaped = False
        for idx in range(start, len(text)):
            ch = text[idx]
            if in_string:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_string = False
                continue
            if ch == '"':
                in_string = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    loaded = _try_load(text[start : idx + 1])
                    if isinstance(loaded, dict):
                        return loaded
                    break
        start = text.find("{", start + 1)
    return None
