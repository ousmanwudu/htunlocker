# HT Unlocker

HT Unlocker contains a FastAPI service, a PySide desktop client, and a React
web portal with a Node.js API. The Python API and Node API are separate
services and use separate configuration.

## Project areas

- `backend/`: FastAPI routes, database models, migrations, and background tasks.
- `desktop/`: PySide client; its supported entrypoint is `flash-desktop`.
- `engines/`: chipset engine adapters, including the MTK adapter.
- `web-backend/`: Express API and Socket.IO server.
- `web-frontend/`: React/Vite portal.
- `mtkclient/`: upstream Git submodule.

## Python API

Install the root requirements and create `backend/.env` from
`backend/.env.example`, then start the API from this directory:

```bash
python -m venv .venv
. .venv/bin/activate
cp backend/.env.example backend/.env
python -m pip install -r requirements.txt
PYTHONPATH=. uvicorn backend.app.main:app --reload --port 8000
```

Database setup and migration instructions are in [backend/readme.md](backend/readme.md).

## Web portal

Configure `web-backend/.env` with the database URL and a private JWT secret.
From `web-backend/`, run `npm install` and `npm run dev`. From
`web-frontend/`, run `npm install` and `npm run dev`; Vite proxies API and
Socket.IO traffic to `http://localhost:4000`.

## Desktop client

From `desktop/`, install the package with `python -m pip install -e .`, then
run `flash-desktop`. The default API URL is `http://127.0.0.1:8000/api/v1`.
