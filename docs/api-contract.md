# API Contract

Base path: `/api`. Interactive OpenAPI documentation is available at `/docs`.

List endpoints accept `skip` (default `0`) and `limit` (default `20`, maximum `100`) and return `items`, `total`, `skip`, and `limit`. Invalid request bodies and parameters return `422`. Invalid operations return `400`, not-found resources return `404`, conflicts return `409`, and unavailable or invalid JSON files return `503`.

Data is persisted in UTF-8 JSON files under `data/`. The two product files remain the catalog source of truth; product details include the original source JSON and SKU variants. Money values are serialized as decimal strings to avoid binary floating-point rounding.

## Health

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Checks API and collection JSON-file availability |

Returns `{"status":"ok","storage":"json"}` when all collection files can be read.

## Products

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/products` | Paginated catalog; optional `category`, `brand`, and `search` filters |
| `GET` | `/products/{product_id}` | Complete normalized product, its SKU variants, and the untouched source JSON in `source` |

Product IDs are `socks` and `gravel` (the two challenge files) plus one ID per extra file `data/products/<id>.json` (same Decathlon catalogue format; built by `apps/api/scripts/build_bike_catalogue.py` from cited public pages, with an `x_source` block listing sources and caveats). Variant identifiers are the source catalog SKU IDs. Product-specific and optional source attributes are preserved rather than inferred or filled with fabricated values.

## Users

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/users` | Create a profile |
| `GET` | `/users/{user_id}` | Read a public profile |
| `PATCH` | `/users/{user_id}` | Update supplied profile fields |
| `DELETE` | `/users/{user_id}` | Delete a profile that has no reviews, orders, or carts |
| `GET` | `/users/{user_id}/orders` | Paginated order history |

Profile creation requires `first_name`, `last_name`, and `email`; experience level, sport, goals, interests, language, and accessibility preferences are optional. Responses contain a display name and personalization settings, but never return the email or full name. This API has no authentication; profile IDs are not authorization credentials.

## Reviews

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/reviews` | Paginated published reviews; optional `product_id` filter and aggregate average rating |
| `POST` | `/reviews` | Create a review for an existing product and user |

Review creation accepts `product_id`, `user_id`, `rating` (1–5), `title`, and `body`. The API does not claim that a review is a verified purchase. Sample reviews use `verified_purchase: false`.

## Carts

Every cart request requires `X-Session-ID` (8–128 letters, digits, `_`, or `-`). The ID identifies an anonymous browser session; it is not an authentication token.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/carts` | Read the session's current cart |
| `POST` | `/carts/items` | Add or increment a catalog SKU |
| `PATCH` | `/carts/items/{item_id}` | Set a line quantity |
| `DELETE` | `/carts/items/{item_id}` | Remove a line |
| `DELETE` | `/carts` | Clear the cart |

Add-item JSON:

```json
{
  "product_id": "socks",
  "variant_id": "source-sku-id",
  "quantity": 1
}
```

Prices are always resolved from the product catalog; client-supplied prices are rejected. Only variants marked available and sellable online can be added. Cart quantities must be between 1 and 99.

## Orders

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/orders/checkout` | Simulate checkout for the session cart |
| `GET` | `/orders/{order_id}` | Read a single order snapshot |

Checkout requires `X-Session-ID`; an optional JSON body may contain `user_id`. An optional `Idempotency-Key` header makes retries for the same session return the original order. Checkout snapshots the current catalog names, variants, and prices, creates a confirmed `simulated: true` order, and marks the cart checked out. No payment is requested or processed. User order history is available at `/users/{user_id}/orders`.

## Auth

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/auth/register` | Create an account (profile fields + `password`, 8–128 chars); returns `token` and the public profile |
| `POST` | `/auth/login` | `email` + `password` → bearer `token` (7 days). Wrong e-mail or password → `401` with the same message |
| `GET` | `/auth/me` | Profile of the `Authorization: Bearer <token>` session; `401` if missing, unknown or expired |
| `POST` | `/auth/logout` | Revokes the session token |

Passwords are hashed with scrypt and stored in `data/credentials.json`; only the SHA-256 of session tokens is stored in `data/sessions.json`. Both files are git-ignored and never returned by the API. Other endpoints keep their previous (unauthenticated) behaviour.

## AI (adaptive page)

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/ai/catalogue` | Every product with type, colours (name + hex), price, rating, 3D hints and, for extra catalogue files, their web sources, retrieval date and caveats |
| `GET` | `/ai/products/{product_id}/facts` | Structured facts extracted from the catalogue JSON (spec groups, benefits, care, warranty); nothing is invented |
| `GET` | `/ai/products/{product_id}/suggestions` | Gear to go with the product (helmet, lights, tubeless kit…): categories with priority, reason and the product-sheet lines that justify them; optional `user_id`, `language` |
| `GET` | `/ai/cart/suggestions` | Requires `X-Session-ID`. Cart item count and subtotal, suggestions for what is in the cart, short advice written by the LLM (validated) or a template; optional `user_id`, `language` |
| `GET` | `/ai/products/{product_id}/page` | Adaptive description and personalised reviews for `socks` or `gravel`; optional `user_id` and `language` (`fr`, `en`, `ar`) |

No `user_id` means an anonymous visitor: the accessible (beginner) level is used and `description.expertise_level_assumed` is `true`; the UI must not label the visitor. With a `user_id`, the profile's `experience_level` (`beginner`, `intermediate`, `expert`) picks the level; without one the engine suggests a level itself (`level.source`: `user_selected`, `rules`, `llm`, `default`). Descriptions written by the LLM are cached in `data/ai_cache.json`; when the LLM is disabled or fails, a template description is returned (`description.generated_by = "template"`). Unknown product or user returns `404`. Configure with `LLM_PROVIDER`, `LLM_API_KEY` (environment variables only, never committed).

Pre-generate the cache: `python apps/api/scripts/pregenerate_ai.py --pause 20`.
End-to-end check against a running API: `python apps/api/scripts/smoke_test.py`. Real LLM test: `LLM_LIVE=1 pytest apps/api/tests/test_llm_live.py`.

## Local JSON records

The API reads and updates these files:

- `data/products/chaussettes.json` and `data/products/velo.json`
- `data/users.json`
- `data/reviews.json`
- `data/orders.json`
- `data/carts.json`

User, review, order, and cart records are JSON arrays of objects. Sample files contain 12 users, 74 reviews, 12 orders, and 12 carts. API tests use temporary copies of these files.
