# Pharmacy Assistant — SQLite backend update

This update adapts the supplied FastAPI + Gemini application to the existing
SQLite database at `database/pharmacy.db`.

## Back up first

Copy your current `backend/app` and `frontend` folders somewhere safe before
replacing files.

## Copy these files into your project

- `backend/app/database.py`
- `backend/app/retrieval.py`
- `backend/app/main.py`
- `backend/app/prompts.py`
- `frontend/index.html`
- `frontend/styles.css`
- `scripts/create_fts_index.py`

Keep your existing `database/pharmacy.db` and `backend/.env`.

## Environment file

The existing Gemini settings remain:

```env
GEMINI_API_KEY=your_actual_key
GEMINI_MODEL=gemini-2.5-flash
FRONTEND_ORIGIN=http://localhost:5500
```

`SQLITE_DB_PATH` is optional. By default, the app uses:

`database/pharmacy.db`

Do not commit `.env`.

## Install dependencies

From the project root, using the same Python environment that runs FastAPI:

```powershell
python -m pip install fastapi "uvicorn[standard]" python-dotenv google-genai
```

The SQLite driver is included with Python. No SQLAlchemy or psycopg driver is
needed by the updated application.

## Build the FTS5 index once

The medicines table has already been imported. Do NOT rerun the Excel import.

```powershell
python scripts/create_fts_index.py
```

This builds an additional full-text search index. It does not duplicate the
medicine records. It can take a few minutes and requires additional disk space.

## Run the backend

From the project root:

```powershell
python -m uvicorn app.main:app --reload --app-dir backend
```

Check:

- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/medicines?limit=5`

## Run the frontend

In a second PowerShell window:

```powershell
cd frontend
python -m http.server 5500
```

Open `http://localhost:5500/`.

## Retrieval behaviour

- Exact medicine-name search is tried first.
- FTS5 is used to identify a medicine name contained in a natural-language
  question, and the complete candidate medicine name must occur in the
  question before a record is selected.
- Prefix suggestions support autocomplete.
- The system deliberately does not choose a medicine based only on a symptom
  or a generic word found in the medicine's uses. This avoids returning an
  arbitrary medicine as a diagnosis.

## Important

This is a local development configuration. The SQLite database is nearly
1 GB and must not be committed to GitHub. The Excel workbook and `.env` must
also remain outside Git history. For deployment, choose a hosted database
that can accommodate the measured database size and indexes.
