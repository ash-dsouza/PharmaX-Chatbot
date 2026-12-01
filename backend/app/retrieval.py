import re
import sqlite3
from typing import Any, Dict, List

from .database import get_connection

TABLE_NAME = "medicines"

# Words that describe the question rather than identify the medicine.
QUESTION_STOPWORDS = {
    "a", "an", "and", "are", "can", "does", "do", "for", "from",
    "give", "how", "i", "is", "it", "me", "medicine", "of", "on",
    "please", "tell", "that", "the", "this", "to", "what", "when",
    "where", "which", "who", "why", "with", "about", "used", "use",
    "uses", "side", "effect", "effects", "benefit", "benefits",
    "work", "works", "working", "take", "taking", "tablet", "drug",
    "information", "explain", "describe", "details", "safety",
    "pregnancy", "alcohol", "kidney", "liver", "breastfeeding",
}


def _normalise_query(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _quote_identifier(identifier: str) -> str:
    # Only used with fixed, known column names from this application's schema.
    return '"' + identifier.replace('"', '""') + '"'


def _medicine_columns(connection: sqlite3.Connection) -> set:
    rows = connection.execute(
        f"PRAGMA table_info({_quote_identifier(TABLE_NAME)})"
    ).fetchall()
    return {row["name"].lower() for row in rows}


def get_suggestions(query: str, limit: int = 8) -> List[str]:
    query = _normalise_query(query)
    if len(query) < 2:
        return []

    safe_limit = max(1, min(int(limit), 20))
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT NAME
            FROM medicines
            WHERE NAME IS NOT NULL
              AND NAME LIKE ? COLLATE NOCASE
            ORDER BY NAME COLLATE NOCASE
            LIMIT ?
            """,
            (query.replace("%", r"\%").replace("_", r"\_") + "%", safe_limit),
        ).fetchall()

    return [row["NAME"] for row in rows if row["NAME"]]


def _fts_tokens(query: str) -> List[str]:
    tokens = re.findall(r"[a-zA-Z0-9]+", query.lower())
    useful = []
    for token in tokens:
        if token in QUESTION_STOPWORDS or len(token) < 2:
            continue
        if token not in useful:
            useful.append(token)
    return useful[:12]


def _find_name_in_question(connection, query: str):
    """
    Use FTS5 over medicine names to find candidate names, then require the
    candidate's complete name to occur in the user's question. This avoids
    selecting an unrelated medicine merely because its uses share a word.
    """
    tokens = _fts_tokens(query)
    if not tokens:
        return None

    match_expression = " OR ".join(
        '"' + token.replace('"', '""') + '"'
        for token in tokens
    )

    try:
        candidates = connection.execute(
            """
            SELECT m.*
            FROM medicines_fts
            JOIN medicines AS m ON m.id = medicines_fts.rowid
            WHERE medicines_fts MATCH ?
            ORDER BY bm25(medicines_fts)
            LIMIT 30
            """,
            (match_expression,),
        ).fetchall()
    except sqlite3.OperationalError:
        # FTS5 may not have been built yet. Exact and prefix retrieval still work.
        return None

    normalised_question = _normalise_query(query)
    matches = []
    for row in candidates:
        name = row["NAME"]
        if name and _normalise_query(name) in normalised_question:
            matches.append(row)

    if not matches:
        return None

    # Prefer the longest full medicine name found in the question.
    matches.sort(key=lambda row: len(row["NAME"] or ""), reverse=True)
    return matches[0]


def cloud_intelligent_search(user_query: str) -> Dict[str, Any]:
    query = _normalise_query(user_query)
    if not query:
        return {"type": "not_found"}

    try:
        with get_connection() as connection:
            columns = _medicine_columns(connection)
            if "name" not in columns:
                return {
                    "type": "error",
                    "message": "The medicines table does not contain a NAME column.",
                }

            # 1. Exact medicine-name match.
            exact_rows = connection.execute(
                """
                SELECT *
                FROM medicines
                WHERE NAME = ? COLLATE NOCASE
                ORDER BY id
                LIMIT 2
                """,
                (query,),
            ).fetchall()

            if exact_rows:
                return {
                    "type": "medicine",
                    "method": "exact",
                    "data": dict(exact_rows[0]),
                }

            # 2. If the question starts with the complete medicine name,
            # extract that medicine name from the question.
            extracted = _find_name_in_question(connection, query)
            if extracted:
                return {
                    "type": "medicine",
                    "method": "fts5_name_match",
                    "data": dict(extracted),
                }

            # 3. Prefix suggestions for partial medicine names.
            suggestions = get_suggestions(query)
            if suggestions:
                return {
                    "type": "suggestions",
                    "method": "prefix",
                    "data": suggestions,
                }

            return {"type": "not_found"}

    except Exception as exc:
        print(f"Medicine retrieval failed: {type(exc).__name__}: {exc}")
        return {
            "type": "error",
            "message": "The medicine database could not be queried.",
        }


def format_db_row_to_text(row: Dict[str, Any]) -> str:
    labels = {
        "name": "Medicine name",
        "contains": "Composition",
        "introduction": "Introduction",
        "uses": "Uses",
        "benefits": "Benefits",
        "side_effect": "Side effects",
        "how_to_use": "How to use",
        "how_works": "How it works",
        "quick_tips": "Quick tips",
        "chemical_class": "Chemical class",
        "habit_forming": "Habit forming",
        "therapeutic_class": "Therapeutic class",
        "action_class": "Action class",
        "safety_advice_to_alcohol": "Alcohol safety",
        "safety_advice_to_pregnancy": "Pregnancy safety",
        "safety_advice_to_breast_feeding": "Breastfeeding safety",
        "safety_advice_to_driving": "Driving safety",
        "safety_advice_to_kidney": "Kidney safety",
        "safety_advice_to_liver": "Liver safety",
    }

    lines = []
    for key, value in row.items():
        label = labels.get(str(key).lower())
        if label and value is not None and str(value).strip():
            lines.append(f"{label}: {value}")

    return "\n".join(lines)
