# SportMate AI engine

Modular Python package for the Decathlon SportMate project. It lives in
`apps/api/app/services/ai_engine/` and touches no backend/frontend file.

**Principle: Python decides, the LLM talks.** Filters, compatibility, ranking and
validation are deterministic. The LLM (optional) only parses ambiguous queries,
rephrases text and summarizes reviews. Every LLM path is validated and has a
deterministic fallback, so the engine works with no LLM at all.

## Public functions

| Function | Purpose |
|---|---|
| `understand_query(query, context)` | FR/EN/AR query → intent, category, sport, level, budget, terrain... |
| `analyze_product(product_data)` | Raw catalogue JSON → verified `ProductFacts` (+ `missing_fields`) |
| `build_sport_profile(events, existing_profile)` | Privacy-aware "Sport DNA" (interests, provisional expertise) |
| `recommend_products(product, candidates, profile, context)` | 4 categories: accessory, alternative, complete equipment, maintenance/second life |
| `search_products(query, catalogue, profile)` | Filters the catalogue with the understood query and ranks by level fit |
| `generate_adaptive_description(product, expertise_level, context)` | Amateur (simple) vs professional (technical) page |
| `select_relevant_reviews(product, reviews, profile, context)` | Shows the customer reviews matching what the user cares about |

Also exported: `AIEngine` (facade holding one LLM provider), `apply_user_overrides`,
`forget_user`, `resolve_expertise`, `AIEngineInputError`.

### Levels
Three levels: `amateur` (backend: `beginner`), `intermediate`, `professional` (backend: `expert`).
`parse_level()` accepts the backend words. Python chooses the level (explicit choice > profile > default `amateur`,
flagged `expertise_level_assumed`); the LLM only writes the text for that level. Intermediate = plain language
with ~6 technical points; amateur = 4; professional = full specs, limits, warranty, spare parts.

### Backend adapters (MongoDB `decathlon_smart_description`)
`app.services.ai_engine.adapters` converts the backend documents; the engine never touches the database.
`product_from_doc` (use the full catalogue JSON in `products.raw` for rich descriptions; thin `attributes` still work but
produce a short page), `level_from_user`, `profile_from_user` (level + interests + goals), `reviews_from_docs`
(joins `users` for reviewer level and `orders` for verified purchases; ignores non-`published`),
`events_from_cart`, `events_from_orders`. Reviews with `is_demo: true` are labelled `MOCK` in the output.
Seed data in the backend schema: `examples/seed/*.json` (`python -m app.services.ai_engine.examples.build_seed_data`);
remove all demo data with `db.reviews.deleteMany({is_demo:true}); db.users.deleteMany({is_demo:true})`.

### Category score (auto-memory of what the user explores)
Every search/view/compare/cart event adds a decayed score to the product category
(`bike`, `bike:mountain`, `socks`...) in `profile.category_interests` (needs consent; half-life 30 days).
Store the profile returned by `build_sport_profile` and send it back next time: a generic search
("vélo") then puts the usual sub-category first (`preferred_category`, reason `matches_your_usual_category`).
It is a ranking boost, never a filter, and an explicit sub-category in the query ("vélo de course") wins.
Events should carry `product_type` and `product_subtype` (e.g. `bike` / `mountain`).

### Search level rules
`understand_query` fills `experience_level` only with what the user wrote ("débutant", "pro").
For some product types it also sets a soft `implied_level` (VTT, road/race bike → `professional`).
`search_products` picks the level in this order: query → implied by product → Sport DNA profile →
accessible default (`level_assumed=true`). Ranking only orders results (level 35%); products of the
requested type are never hidden. The user is never labelled: `implied_level` is a ranking hint, not a profile fact.

## Setup

Python ≥ 3.12. Dependencies: `pydantic>=2`, `httpx`; optional `python-dotenv`. Tests: `pytest`.

```bash
cd apps/api
pip install pydantic httpx pytest
python -m pytest tests/ai_engine -q            # 118 tests, no network needed
python -m app.services.ai_engine.examples.run_demo   # writes examples/output/*.json
```

## Configuration (environment variables only)

See `.env.example`. `LLM_PROVIDER=none` (default) = templates/rules only.
Free hosting option: Groq's free tier through its OpenAI-compatible API
(`LLM_PROVIDER=groq`, `LLM_API_KEY` set in the host's env vars — Render, etc.).
The key is never hardcoded, never logged, never in `repr(Settings)`, and never goes to the frontend.
A missing/incomplete config falls back to template mode with a warning.

## Usage

```python
from app.services.ai_engine import (
    analyze_product, understand_query, build_sport_profile,
    recommend_products, generate_adaptive_description, select_relevant_reviews)

q = understand_query("casque pour mon vélo gravel, budget max 50 euros")
profile = build_sport_profile(events)                       # events from the backend
desc = generate_adaptive_description(product_json, "professional", {"language": "fr"})
recs = recommend_products(product_json, candidates, profile, {"language": "en", "budget_max": 1500, "currency": "EUR"})
reviews = select_relevant_reviews(product_json, reviews_from_db, profile, {"language": "fr"})
```

Product inputs accept the raw catalogue JSON (`supermodelId` format), a normalized dict,
or `ProductFacts`. Invalid input raises `AIEngineInputError` (a `ValueError`; map it to HTTP 422).
Example inputs and generated outputs: `examples/input/` and `examples/output/`.

## FastAPI integration (example — the backend files are yours to write)

```python
from fastapi import APIRouter, HTTPException
from app.services.ai_engine import (AIEngineInputError, generate_adaptive_description,
                                     recommend_products)

router = APIRouter(prefix="/ai", tags=["ai"])

@router.post("/description")
def description(body: dict):
    try:
        return generate_adaptive_description(
            body["product"], body.get("expertise_level"), body.get("context")).model_dump(mode="json")
    except AIEngineInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
```

Engine functions are synchronous and CPU-light; LLM calls block up to
`LLM_TIMEOUT_SECONDS`, so declare the route with plain `def` (FastAPI runs it in a thread pool).
`include_router` it from your existing `main.py`; this package does not edit it.
Pre-generate/cache descriptions per `(product_id, level, language)` for the demo to avoid LLM latency.

## Architecture and decisions

```
understand_query ─ rules (FR/EN/AR) ─ low confidence? ─ LLM fills gaps only (sanitized)
analyze_product  ─ catalogue JSON → ProductFacts (specs, spec_groups, compat tokens, missing_fields)
build_sport_profile ─ recency decay, consent flags, overrides, provisional expertise
recommend_products ─ hard filters → classify (4 categories) → compatibility → weighted score
                     → per-category selection → template explanation → optional LLM wording (validated)
generate_adaptive_description ─ template, or LLM → validator (numbers, markup, compat claims) → retry once → template
select_relevant_reviews ─ weighted relevance, balanced pick, template/LLM summary (validated)
```

- **No fabrication.** The grounding validator rejects any LLM number that is not in the product
  facts, HTML, and compatibility claims not backed by data. Missing data is reported, never filled.
- **Compatibility is verified, not guessed.** Technical accessories (pumps, bags, racks, tires,
  spare parts, cycling shoes) are recommended only if their `compatible_with` tokens match the main
  product (`id`, `type`, `type:subtype`, `sport:x`, tokens like `wheel_size:700`). A candidate that
  declares tokens that don't match is excluded as incompatible; one with no data is excluded as unverified.
  Universal accessories (helmet, bottle...) get status `sport_match`, never "verified".
- **Score ≠ confidence.** Score weights: sport .25, category .20, expertise .15, budget .15,
  affinity .10, rating (Bayesian-shrunk) .10, compatibility .05. Confidence measures how much data backs it.
- **Hard constraints before ranking:** same product, unavailable, strict budget (and currency/unknown price).
- **Privacy.** Sport DNA stores no personal data; behaviour is ignored when `consent.personalization=False`;
  purchases need `purchase_history` consent; inferred expertise is provisional and user choices always win;
  `forget_user()` resets. When the level is unknown the UI gets `expertise_level_assumed=true`
  and must not label the user.
- **Reviews.** The catalogue only has the aggregate rating, so review texts must come from the backend.

## Honest limits

- **No real LLM call was tested** (no key/network in the build environment). The OpenAI-compatible
  client is tested with a mocked HTTP transport (success, JSON fences, retries, 429/5xx, network errors,
  key not leaked). Test your Groq key once locally before the demo; if it fails the engine silently uses templates.
- **Reviews (`mock_reviews.json`) and the candidate catalogue (`mock_catalogue.json`) are MOCK data** written for
  the demo; outputs derived from them carry `MOCK` warnings. Only `velo.json` and `chaussettes.json` are real.
  The real catalogue has no cross-product compatibility data, so real accessory recommendations
  will only appear once products carry `compatible_with`.
- Precision@3/NDCG@3 are implemented (`recommendations/metrics.py`) and checked on a small hand-labelled MOCK set; that is a
  sanity check, not a real evaluation.
- Description text quotes catalogue values as written (French). `fr`/`en` templates exist; `ar` uses English labels.
  The bike data is inconsistent on weight (10.5 vs 10.88 kg); the engine shows catalogue lines as they are.
- Arabic/Derja query understanding is rule-based on common words, not a full NLP model.
