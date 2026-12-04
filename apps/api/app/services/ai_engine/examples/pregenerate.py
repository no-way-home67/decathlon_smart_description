"""Fill ``examples/seed/ai_cache.json`` with LLM descriptions (3 levels x products).

Windows CMD:  set LLM_PROVIDER=groq  &  set LLM_API_KEY=...  &  python -m app.services.ai_engine.examples.pregenerate
Re-run it: cached entries are skipped (use --force to redo). Rate-limited ones can be retried later.
"""
from __future__ import annotations

import argparse

from app.services.ai_engine.store import JsonStore, pregenerate


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--langs", default="fr")
    ap.add_argument("--pause", type=float, default=8.0)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    store = JsonStore(a.data_dir)
    n = pregenerate(store, languages=tuple(a.langs.split(",")), pause=a.pause, force=a.force)
    print(f"done: {n} new LLM descriptions cached in {store.cache.path}")


if __name__ == "__main__":
    main()
