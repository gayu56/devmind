# DevMind MVP

Local-first multi-agent coding system MVP based on the architecture plan.

## Configuration

Copy [.env.example](.env.example) to `.env` and set `OPENROUTER_API_KEY` (and `PAGEINDEX_API_KEY` when you use PageIndex). The app loads `.env` from the project root.

## Run (API)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
uvicorn backend.api.main:app --reload
```

API listens on `http://127.0.0.1:8000` by default.

## Run (UI)

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The dev server proxies `/api` to the backend.

To point the UI at another API URL (e.g. production), create `frontend/.env` with:

```bash
VITE_API_BASE=http://127.0.0.1:8000
```

## Test

```bash
pytest
```
