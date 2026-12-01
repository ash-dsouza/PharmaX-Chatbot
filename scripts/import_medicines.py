
import sqlite3
from pathlib import Path
from openpyxl import load_workbook

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

EXCEL_FILE = BASE_DIR / "data" / "medicines.xlsx"
DATABASE_DIR = BASE_DIR / "database"
DATABASE_FILE = DATABASE_DIR / "pharmacy.db"

TABLE_NAME = "medicines"
BATCH_SIZE = 1000


def import_medicines():

    if not EXCEL_FILE.exists():
        raise FileNotFoundError(
            f"Excel file not found: {EXCEL_FILE}"
        )

    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    print("Opening Excel workbook...")

    workbook = load_workbook(
        EXCEL_FILE,
        read_only=True,
        data_only=True
    )

    worksheet = workbook["Sheet1"]

    rows = worksheet.iter_rows(values_only=True)

    headers = next(rows)

    headers = [str(header).strip() for header in headers]

    if len(headers) != 20 or headers[0] != "NAME":
        raise ValueError(
            "Unexpected Excel structure. "
            "Please verify the worksheet headers."
        )

    connection = sqlite3.connect(str(DATABASE_FILE))
    cursor = connection.cursor()

    try:
        # Prevent accidentally importing the same dataset twice.
        existing = cursor.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name=?",
            (TABLE_NAME,)
        ).fetchone()

        if existing:
            raise RuntimeError(
                "The medicines table already exists. "
                "Import cancelled to prevent duplicate records. "
                "Do not delete it until you have checked its contents."
            )

        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")

        # Create table using the original Excel column names.
        columns_sql = ", ".join(
            f'"{header}" TEXT'
            for header in headers
        )

        cursor.execute(
            f'CREATE TABLE "{TABLE_NAME}" '
            f'(id INTEGER PRIMARY KEY AUTOINCREMENT, {columns_sql})'
        )

        placeholders = ", ".join(
            ["?"] * len(headers)
        )

        column_names = ", ".join(
            f'"{header}"' for header in headers
        )

        insert_sql = (
            f'INSERT INTO "{TABLE_NAME}" '
            f'({column_names}) VALUES ({placeholders})'
        )

        batch = []
        imported_count = 0

        print("Importing medicine records...")

        for row in rows:

            if not row or all(value is None for value in row):
                continue

            cleaned_row = tuple(
                None if value is None else str(value)
                for value in row
            )

            batch.append(cleaned_row)

            if len(batch) >= BATCH_SIZE:

                cursor.executemany(insert_sql, batch)
                imported_count += len(batch)

                connection.commit()

                batch.clear()

                print(
                    f"Imported {imported_count:,} records..."
                )

        # Insert remaining records.
        if batch:
            cursor.executemany(insert_sql, batch)
            imported_count += len(batch)
            connection.commit()

        # Create indexes for medicine lookup.
        cursor.execute(
            'CREATE INDEX idx_medicines_name '
            'ON medicines(NAME COLLATE NOCASE)'
        )

        cursor.execute(
            'CREATE INDEX idx_medicines_contains '
            'ON medicines(CONTAINS)'
        )

        connection.commit()

        # Verify imported record count.
        result = cursor.execute(
            "SELECT COUNT(*) FROM medicines"
        ).fetchone()

        print("\nImport completed successfully!")
        print(f"Records imported: {result[0]:,}")
        print(f"Database location: {DATABASE_FILE}")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
        workbook.close()


if __name__ == "__main__":
    import_medicines()
