"""Anti-hallucination checks: LLM text must be grounded in the verified facts."""
from __future__ import annotations

import json
import re
from collections.abc import Iterable

from ..schemas.product import ProductFacts
from ..textutils import number_tokens

_HTML_RE = re.compile(r"<\s*/?\s*[a-zA-Z][^>]*>")
_COMPAT_WORDS_RE = re.compile(
    r"compatib|\bfits?\b|\bfit\b|s'adapte|convient (?:a|aux)|adapte (?:a|aux)|"
    r"متوافق|يناسب"
)


def facts_numbers(facts: ProductFacts) -> set[str]:
    """Every numeric token that appears anywhere in the verified facts."""
    return number_tokens(json.dumps(facts.model_dump(mode="json"), ensure_ascii=False))


def ungrounded_numbers(texts: Iterable[str], allowed: set[str]) -> list[str]:
    """Numbers used in ``texts`` that are not in ``allowed`` (sorted)."""
    found: set[str] = set()
    for text in texts:
        found |= number_tokens(text)
    return sorted(found - allowed)


def contains_markup(text: str) -> bool:
    return bool(_HTML_RE.search(text))


def claims_compatibility(text: str) -> bool:
    """True when ``text`` talks about compatibility / fitting."""
    from ..textutils import normalize

    return bool(_COMPAT_WORDS_RE.search(normalize(text)))
