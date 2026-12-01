# PharmaX – Pharmacy Assistant

PharmaX is an AI-powered pharmacy assistant built with a **FastAPI backend, SQLite database, and Gemini API**. It helps users retrieve medicine information from a locally stored dataset and ask questions through a chatbot interface.

## Features

- **Medicine information retrieval:** Search a dataset containing approximately 192,807 medicine records.
- **Exact name matching:** Retrieve medicine records using medicine names.
- **Full-text search:** Use SQLite FTS5 to identify medicine names mentioned in natural-language questions.
- **Autocomplete:** Suggest medicine names as users type.
- **AI-powered responses:** Use Google's Gemini API to generate conversational responses based on retrieved medicine information.
- **REST API:** Expose endpoints through FastAPI with interactive Swagger documentation.
- **Evaluation:** Run API-level evaluation using predefined test cases.

> Search currently supports exact matching, FTS5-based retrieval, and prefix-based autocomplete. Typo-tolerant fuzzy matching is not currently implemented.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| Database | SQLite, SQLite FTS5 |
| AI integration | Google Gemini API |
| API documentation | Swagger UI, OpenAPI |
| Evaluation | Python, JSON |

## Project Structure

```text
PharmaX-Chatbot/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── prompts.py
│   │   └── retrieval.py
│   └── requirements.txt
├── data/
│   └── README.md
├── evaluation/
│   ├── results/
│   ├── evaluate.py
│   └── test_cases.json
├── frontend/
│   ├── index.html
│   └── styles.css
├── scripts/
│   ├── create_fts_index.py
│   ├── import_medicines.py
│   └── verify_database.py
├── .gitignore
└── README.md
```

The SQLite database and original Excel workbook are stored locally and are not included in the repository.

## Prerequisites

- Python 3.9 or later
- Google Gemini API key
- Medicine dataset in Excel format, if creating a new local database

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/ash-dsouza/PharmaX-Chatbot.git
cd PharmaX-Chatbot
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS/Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r backend/requirements.txt
```

### 4. Configure environment variables

Create `backend/.env` and add:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_supported_gemini_model
FRONTEND_ORIGIN=http://localhost:5500
```

Use a Gemini model currently available to your API key. Never commit your `.env` file or expose your API key.

### 5. Prepare the SQLite database

If you already have a populated `database/pharmacy.db`, keep using it. **Do not run the import script again against an existing database.**

For a fresh setup:

1. Obtain the medicine Excel workbook separately.
2. Place it at `data/medicines.xlsx`.
3. Run the import script:

```bash
python scripts/import_medicines.py
```

The script creates `database/pharmacy.db`, imports the medicine records in batches, and creates database indexes. It refuses to import if the `medicines` table already exists.

### 6. Create the full-text search index

After importing the dataset into a new database, run:

```bash
python scripts/create_fts_index.py
```

This creates the SQLite FTS5 index used by the retrieval layer. It may take some time for a large dataset.

For an existing database, only run this if the FTS5 index has not already been created or needs rebuilding.

### 7. Verify the database

```bash
python scripts/verify_database.py
```

### 8. Start the backend

From the project root:

```bash
python -m uvicorn app.main:app --reload --app-dir backend
```

The API will be available at:

- API: http://localhost:8000
- Swagger documentation: http://localhost:8000/docs
- ReDoc documentation: http://localhost:8000/redoc
- Health check: http://localhost:8000/health

### 9. Start the frontend

Open a second terminal:

```bash
cd frontend
python -m http.server 5500
```

Open http://localhost:5500 in your browser.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API welcome and basic information |
| GET | `/health` | API, database, and Gemini configuration status |
| GET | `/medicines` | Retrieve medicine records |
| GET | `/suggestions` | Get medicine-name autocomplete suggestions |
| POST | `/chat` | Submit a question to the pharmacy assistant |

For request schemas, response details, and interactive testing, visit `/docs` while the backend is running.

## Search and Retrieval

PharmaX uses a combination of retrieval techniques:

1. **Exact matching:** Looks for an exact medicine-name match.
2. **FTS5 retrieval:** Uses SQLite full-text search to identify relevant medicine-name candidates mentioned in a question.
3. **Prefix autocomplete:** Suggests medicine names based on the characters entered by the user.

The application avoids recommending arbitrary medicines based only on symptom or keyword overlap.

## Evaluation

Run the evaluation script from the project root while the API is running:

```bash
python evaluation/evaluate.py
```

Evaluation cases are stored in `evaluation/test_cases.json`. Generated evaluation reports are stored in `evaluation/results/`.

The evaluation checks are basic software-level heuristics. They do not establish clinical accuracy or medical safety.

## Security and Data

- Keep API keys and credentials in `backend/.env`.
- Do not commit the SQLite database, Excel dataset, or other private data files.
- The dataset must be obtained separately; it is not distributed with this repository.
- The API currently does not implement user authentication.

## Limitations and Disclaimer

- Search results depend on the quality and completeness of the underlying medicine dataset.
- Typo-tolerant fuzzy matching is not currently implemented.
- Gemini responses may be unavailable temporarily due to API or model service limitations.
- Medicine information may be incomplete or outdated.

**PharmaX is an educational software project and is not a substitute for professional medical advice, diagnosis, or treatment. Always consult a qualified pharmacist or healthcare professional for medicine-related decisions.**