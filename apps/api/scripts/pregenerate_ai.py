"""Generate the 3 levels x products descriptions with the LLM and cache them in data/ai_cache.json.

From the repository root (Windows CMD):
    set LLM_PROVIDER=groq
    set LLM_API_KEY=<your key>
    python apps\\api\\scripts\\pregenerate_ai.py --pause 20
Cached entries are skipped; re-run it after a rate limit (HTTP 429).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import DATA_DIR  # noqa: E402
from app.repositories.json_store import JsonFileStore  # noqa: E402
from app.services.ai import all_product_facts, description_cache  # noqa: E402
from app.services.ai_engine.store import pregenerate  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--langs", default="fr")
    ap.add_argument("--pause", type=float, default=8.0)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    store = JsonFileStore(DATA_DIR)
    cache = description_cache(store)
    n = pregenerate(all_product_facts(store), cache, tuple(a.langs.split(",")), pause=a.pause, force=a.force)
    print(f"done: {n} new LLM descriptions cached in {cache.path}")


if __name__ == "__main__":
    main()
