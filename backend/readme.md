# Python API backend

The FastAPI application is `backend.app.main:app`. The API is mounted under
`/api/v1`; `/health` is available for a basic process check.

## Local setup

1. Copy `backend/.env.example` to `backend/.env` and set private credentials.
   Keep the local file out of source control.
2. Install the packages in `backend/requirements.txt` into your virtual
   environment.
3. Start PostgreSQL and apply the Alembic migration from the project root:

   ```bash
   alembic -c backend/alembic.ini upgrade head
   ```

4. Start the API from the project root:

   ```bash
   PYTHONPATH=. .venv/bin/uvicorn backend.app.main:app --reload --port 8000
   ```

The desktop client uses the Python API. The separate Node web backend serves
the web portal and has its own setup in `web-backend/`.
