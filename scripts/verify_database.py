
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "pharmacy.db"

connection = sqlite3.connect(str(DB_PATH))
connection.row_factory = sqlite3.Row

cursor = connection.cursor()

print("\n========== DATABASE VERIFICATION ==========\n")

# 1. Total records
count = cursor.execute(
    "SELECT COUNT(*) FROM medicines"
).fetchone()[0]

print(f"Total medicine records: {count:,}")

# 2. Column names
columns = cursor.execute(
    "PRAGMA table_info(medicines)"
).fetchall()

print("\nColumns:")

for column in columns:
    print(f"- {column['name']}")

# 3. Missing medicine names
missing_names = cursor.execute(
    'SELECT COUNT(*) FROM medicines '
    'WHERE NAME IS NULL OR TRIM(NAME) = ""'
).fetchone()[0]

print(f"\nRecords with missing medicine names: {missing_names:,}")

# 4. Duplicate medicine names
duplicates = cursor.execute(
    """
    SELECT COUNT(*)
    FROM (
        SELECT NAME
        FROM medicines
        WHERE NAME IS NOT NULL
        GROUP BY NAME COLLATE NOCASE
        HAVING COUNT(*) > 1
    )
    """
).fetchone()[0]

print(f"Medicine names appearing more than once: {duplicates:,}")

# 5. Sample records
print("\nSample medicine records:")

samples = cursor.execute(
    """
    SELECT NAME, CONTAINS, USES
    FROM medicines
    WHERE NAME IS NOT NULL
    LIMIT 5
    """
).fetchall()

for medicine in samples:
    print("\nMedicine:", medicine["NAME"])
    print("Contains:", medicine["CONTAINS"])
    print("Uses:", medicine["USES"])

# 6. Database file size
size_mb = DB_PATH.stat().st_size / (1024 * 1024)

print(f"\nDatabase file size: {size_mb:.2f} MB")

# 7. FTS5 availability
try:
    cursor.execute(
        "CREATE VIRTUAL TABLE temp.fts5_check USING fts5(content)"
    )
    cursor.execute("DROP TABLE temp.fts5_check")
    print("SQLite FTS5 support: Available")
except sqlite3.OperationalError as error:
    print("SQLite FTS5 support: Unavailable")
    print("Reason:", error)

print("\n========== VERIFICATION COMPLETE ==========")

connection.close()
