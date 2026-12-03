# Decathlon Smart Description

**An adaptive product experience that changes according to the product and the needs of the user.**

A hackathon project for Decathlon that explores intelligent product descriptions and dynamic interfaces.

A pair of sports socks and a technical gravel bike should not have the same product page!

## Features

- Adaptive product pages for sports socks and a gravel bike.
- Product information based on the supplied JSON data.
- Product-specific images, specifications, and benefits.
- Simplified reading mode.
- FastAPI backend for product data and health checks.
- AI-powered explanations and recommendations (planned).

## Tech Stack

- **Frontend:** React, TypeScript, Vite
- **Backend:** Python, FastAPI, Pydantic
- **Data:** JSON
- **Infrastructure:** Docker, Docker Compose, Qdrant
- **Testing:** Pytest, ESLint, TypeScript

## Architecture

The project is organized as a monorepo with two main applications:

- `apps/web`: React frontend.
- `apps/api`: FastAPI backend.

Product data is stored in JSON files inside `data/`.

The frontend currently uses its own product presentation data. Frontend-to-backend integration is planned.

## Project Structure

```text
├── apps/
│   ├── web/                    # Frontend (e.g., Next.js, React, Vue)
│   │   ├── src/
│   │   ├── public/
│   │   └── package.json
│   └── api/                    # Backend & AI Engine (e.g., FastAPI, Flask)
│       ├── app/
│       │   ├── api/            # Route handlers / endpoints
│       │   ├── core/           # Config, security, environment setup
│       │   ├── models/         # Pydantic schemas & database models
│       │   ├── services/       # Business logic & AI orchestration
│       │   │   ├── llm/        # Prompt templates, chains, agent logic
│       │   │   └── rag/        # Embeddings, vector DB queries, chunking
│       │   └── main.py         # App entry point
│       ├── tests/
│       └── pyproject.toml      # Python dependencies (uv or Poetry)
├── data/                       # Local datasets, raw documents (gitignored)
├── notebooks/                  # Jupyter notebooks for AI prototyping
├── scripts/                    # Automation (e.g., data ingestion, DB seeding)
├── docker-compose.yml          # Local orchestration (Web + API + Vector DB)
└── README.md
```

## Getting Started

### Requirements

- Node.js 22.12+
- Python 3.12+
- Docker and Docker Compose

### Run with Docker

```bash
git clone https://github.com/no-way-home67/decathlon_smart_description.git

cd decathlon_smart_description

docker compose up --build
```

### Available Services

| Service | URL |
|---|---|
| Frontend | http://localhost:4173 |
| Backend API | http://localhost:8000 |
| API Documentation | http://localhost:8000/docs |
| Health Check | http://localhost:8000/api/health |
| Product Catalog | http://localhost:8000/api/v1/products |
| Qdrant | http://localhost:6333/dashboard |

To stop the services:

```bash
docker compose down
```

### Run Locally

**Frontend:**

```bash
npm ci
npm run dev
```

**Backend (macOS/Linux):**

```bash
python3 -m venv apps/api/.venv

apps/api/.venv/bin/pip install -e "apps/api[dev]"

apps/api/.venv/bin/uvicorn app.main:app --app-dir apps/api --reload
```

**Backend (Windows):**

```powershell
python -m venv apps\api\.venv

apps\api\.venv\Scripts\python.exe -m pip install -e "apps\api[dev]"

apps\api\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir apps\api --reload
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Check API status |
| GET | `/api/v1/products` | List products |
| GET | `/api/v1/products/{product_id}` | Get product details |

Interactive documentation: http://localhost:8000/docs

## Development

**Frontend checks:**

```bash
npm run lint
npm run typecheck
npm run build
```

**Backend tests:**

```bash
apps/api/.venv/bin/python -m pytest apps/api/tests
```

**One product. Different needs. One adaptive experience.**