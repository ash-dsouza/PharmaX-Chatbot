# Pharmacy Assistant

Angular-free starter frontend + FastAPI backend for a Supabase PostgreSQL-backed medicine information chatbot using Gemini.

## Project layout

- `backend/app/`: FastAPI application, database connection, retrieval and prompt.
- `backend/.env`: local credentials (create this from `.env.example`).
- `frontend/`: static chatbot interface.
- `data/`: source Excel workbook.
- `scripts/`: data migration utility.
- `evaluation/`: API-level evaluation cases and JSON reports.

## Setup

1. Put your existing `medicines.xlsx` at `data/medicines.xlsx`.
2. Copy `backend/.env.example` to `backend/.env`.
3. Fill in `DB_CONNECTION_STRING` and `GEMINI_API_KEY`.
4. Install dependencies:

   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate

   pip install -r backend/requirements.txt
   ```

5. If you need to import the workbook into an empty table:

   ```bash
   python scripts/migrate.py
   ```

   The script refuses to append to a non-empty table to avoid accidental duplicates.
   `python scripts/migrate.py --replace` truncates `public.medicines` before importing.
   This is destructive: use it only when you intentionally want to replace all rows.

6. Start the API from the project root:

   ```bash
   uvicorn app.main:app --reload --app-dir backend
   ```

7. Open `http://localhost:8000/docs` to test the API.
8. Open `frontend/index.html` in a browser to use the included simple interface.
9. Run evaluation in another terminal:

   ```bash
   python evaluation/evaluate.py
   ```

## Database assumptions

- Supabase PostgreSQL database.
- Table name: `public.medicines`.
- Medicine-name column: `NAME` or `name`.
- Search fields are detected if present: `NAME`, `CONTAINS`, `USES`, `BENEFITS`.
- The response formatter recognises `SIDE_EFFECT`, `HOW_TO_USE`,
  `SAFETY_ADVICE_TO_ALCOHOL`, and `SAFETY_ADVICE_TO_PREGNANCY`.

The migration script creates the table from the Excel headers if it does not exist.
If the table already exists, ensure its column names match the workbook headers.

## Notes

- Keep credentials out of Git.
- PostgreSQL full-text search is not typo-tolerant fuzzy matching.
- The evaluation phrase checks are basic heuristics, not proof of clinical safety.
- Do not use this application as a substitute for a pharmacist or clinician.
