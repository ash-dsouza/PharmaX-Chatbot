from pathlib import Path
import sqlite3

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_FILE = PROJECT_ROOT / "database" / "pharmacy.db"


def main():
    if not DATABASE_FILE.exists():
        raise FileNotFoundError(
            f"Database not found: {DATABASE_FILE}. Import the workbook first."
        )

    connection = sqlite3.connect(str(DATABASE_FILE), timeout=60)

    try:
        connection.execute("PRAGMA journal_mode=WAL")

        # External-content FTS index: the medicine data remains in medicines.
        connection.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS medicines_fts
            USING fts5(
                NAME,
                CONTAINS,
                USES,
                BENEFITS,
                content='medicines',
                content_rowid='id',
                tokenize='unicode61 remove_diacritics 2'
            )
            """
        )

        # Keep the FTS index in sync if medicine rows are later changed.
        connection.executescript(
            """
            CREATE TRIGGER IF NOT EXISTS medicines_ai AFTER INSERT ON medicines BEGIN
                INSERT INTO medicines_fts(rowid, NAME, CONTAINS, USES, BENEFITS)
                VALUES (new.id, new.NAME, new.CONTAINS, new.USES, new.BENEFITS);
            END;

            CREATE TRIGGER IF NOT EXISTS medicines_ad AFTER DELETE ON medicines BEGIN
                INSERT INTO medicines_fts(
                    medicines_fts, rowid, NAME, CONTAINS, USES, BENEFITS
                )
                VALUES (
                    'delete', old.id, old.NAME, old.CONTAINS, old.USES, old.BENEFITS
                );
            END;

            CREATE TRIGGER IF NOT EXISTS medicines_au
            AFTER UPDATE OF NAME, CONTAINS, USES, BENEFITS ON medicines BEGIN
                INSERT INTO medicines_fts(
                    medicines_fts, rowid, NAME, CONTAINS, USES, BENEFITS
                )
                VALUES (
                    'delete', old.id, old.NAME, old.CONTAINS, old.USES, old.BENEFITS
                );
                INSERT INTO medicines_fts(rowid, NAME, CONTAINS, USES, BENEFITS)
                VALUES (new.id, new.NAME, new.CONTAINS, new.USES, new.BENEFITS);
            END;
            """
        )

        print("Building FTS5 index. This may take a few minutes...")
        connection.execute(
            "INSERT INTO medicines_fts(medicines_fts) VALUES ('rebuild')"
        )
        connection.commit()

        count = connection.execute(
            "SELECT COUNT(*) FROM medicines_fts"
        ).fetchone()[0]

        print(f"FTS5 index created successfully. Indexed records: {count:,}")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
