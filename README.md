# Decathlon Smart Description

> Product pages and backend services that adapt to each Decathlon product and sports user.

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)](https://fastapi.tiangolo.com/)

**Quick links:** [API docs](http://localhost:8000/docs) · [API contract](docs/api-contract.md) · [Issues](https://github.com/no-way-home67/decathlon_smart_description/issues)

---

## ✨ Features

- Product details for socks and a gravel bike, preserving the complete, distinct source JSON for each product.
- Product catalog search, brand/category filters, and pagination.
- User profile create/read/update/delete with private contact fields omitted from API responses.
- Product reviews and ratings; sample reviews are never marked as verified purchases.
- Anonymous shopping carts identified by `X-Session-ID`; prices and variant availability come from the catalog.
- Simulated checkout with order snapshots and optional idempotency keys. No payment is processed.

## 🏗️ Architecture

This repository is a small monorepo. The React application lives in `apps/web`; the FastAPI application in `apps/api` reads products from JSON and persists user, review, cart, and order records in local JSON files. No database server or external service is required.

The data files are:

- `data/products/chaussettes.json` and `data/products/velo.json`: the two source product catalogs provided for the challenge.
- `data/products/vtt-st530.json`, `vtt-feel700s.json`, `route-edr-af-105.json`, `ville-elops520.json`, `vtc-riverside500.json`: extra Decathlon bikes added as the challenge allows, written from cited public pages (see `x_source` in each file and `apps/api/scripts/build_bike_catalogue.py`). Prices come from the cited page and may differ on decathlon.fr; colour hex codes are approximations; stock is simulated.
- `data/users.json`: 12 fictional user profiles.
- `data/reviews.json`: 74 illustrative reviews (ids `seed-review-*` and `demo-review-*`, all `verified_purchase: false`).
- `data/orders.json`: 12 sample order records.
- `data/carts.json`: 12 sample carts.

Sample user emails use the reserved `example.com` domain. Sample order and cart prices, currencies, and SKU references are derived from the supplied product catalogs. Docker Compose mounts `data/` read/write, so API changes persist in these files.

Authentication and real payment processing are not implemented. The AI engine (`apps/api/app/services/ai_engine`) is optional: without an LLM key it uses deterministic templates. Do not use this challenge prototype to store real personal or payment data.

## 🛠️ Tech Stack

- **Frontend:** React, TypeScript, Vite
- **Backend:** Python 3.12+, FastAPI, Pydantic
- **Persistence:** Local JSON files
- **Testing:** Pytest, HTTPX
- **Local orchestration:** Docker Compose

## 🚀 Getting Started

### Prerequisites

- Python 3.12 or newer
- Docker with Docker Compose (optional)
- Node.js 22.12+ and npm for frontend development

### Quick Start (Docker)

```powershell
docker compose up --build
```

Services:

| Service | URL |
|---|---|
| Frontend | http://localhost:4173 |
| Backend API | http://localhost:8000 |
| Interactive API docs | http://localhost:8000/docs |
| Health | http://localhost:8000/api/health |

Stop the services with `docker compose down`. The API writes data to the repository's `data/` directory through a bind mount.

### Manual Setup

Install and start the backend from the repository root:

```powershell
python -m venv apps\api\.venv
apps\api\.venv\Scripts\python.exe -m pip install -e "apps\api[dev]"
apps\api\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir apps\api --reload
```

Run the frontend separately with `npm ci` and `npm run dev` from the repository root.

## 📂 Project Structure

```text
├── apps/
│   ├── web/                         # React frontend
│   └── api/
│       ├── app/
│       │   ├── api/routes/          # Health, products, users, reviews, carts, orders
│       │   ├── core/                # Paths, dependencies, and API errors
│       │   ├── models/              # Pydantic request and response schemas
│       │   ├── repositories/        # JSON file storage
│       │   ├── services/            # Catalog and domain logic
│       │   └── main.py              # FastAPI app and lifespan
│       ├── tests/
│       └── pyproject.toml
├── data/
│   ├── products/                    # chaussettes.json and velo.json
│   ├── users.json
│   ├── reviews.json
│   ├── orders.json
│   └── carts.json
├── docs/
│   └── api-contract.md
├── docker-compose.yml
└── README.md
```

## ⚙️ Environment Variables

No environment variables are required. Optional, for LLM-written descriptions: `LLM_PROVIDER=groq` and `LLM_API_KEY` (set them in your shell or host settings; never commit them; `.env` is git-ignored). The API resolves `data/` relative to the repository root; Docker Compose mounts that directory into the API container.

## 🧪 Running Tests

```powershell
apps\api\.venv\Scripts\python.exe -m pytest -c apps\api\pyproject.toml apps\api\tests
```

Backend tests use a temporary copy of the JSON data and do not modify the checked-in records.

Frontend checks:

```powershell
npm run lint
npm run typecheck
npm run build
```

## 🗺️ Roadmap

- Connect the frontend product page to the catalog API.
- Add accessible product guidance and contextual recommendations.
- Explore optional AI-assisted descriptions after the core experience is validated.

## 🤝 Contributing

Create a feature branch, keep changes focused, and run the relevant backend or frontend checks before opening a pull request. Never commit real customer data or credentials.

## 📄 License

No license has been declared yet.
