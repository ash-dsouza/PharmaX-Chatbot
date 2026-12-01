import argparse
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / "backend" / ".env"
DATA_FILE = PROJECT_ROOT / "data" / "medicines.xlsx"

load_dotenv(ENV_FILE)


def build_engine():
    url = os.getenv("DB_CONNECTION_STRING")
    if not url:
        raise RuntimeError(
            f"DB_CONNECTION_STRING is missing. Add it to {ENV_FILE}"
        )

    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    elif url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)

    return create_engine(url, pool_pre_ping=True)


def main():
    parser = argparse.ArgumentParser(
        description="Import medicines.xlsx into Supabase PostgreSQL."
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Delete existing rows before importing. Use carefully.",
    )
    args = parser.parse_args()

    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    dataframe = pd.read_excel(DATA_FILE)
    if dataframe.empty:
        raise ValueError("The Excel dataset contains no rows.")

    # Remove completely empty rows and columns.
    dataframe = dataframe.dropna(how="all").dropna(axis=1, how="all")

    # Clean Excel headers while preserving their case and meaning.
    dataframe.columns = [
        str(column).replace("\ufeff", "").strip()
        for column in dataframe.columns
    ]

    if any(not column for column in dataframe.columns):
        raise ValueError("The Excel file contains an empty column name.")

    engine = build_engine()

    with engine.begin() as connection:
        exists = connection.execute(
            text("""
                SELECT to_regclass('public.medicines') IS NOT NULL
            """)
        ).scalar()

        if exists and args.replace:
            connection.execute(text("TRUNCATE TABLE public.medicines"))

        elif exists:
            count = connection.execute(
                text("SELECT COUNT(*) FROM public.medicines")
            ).scalar_one()

            if count > 0:
                raise RuntimeError(
                    f"public.medicines already contains {count} rows. "
                    "Import cancelled to prevent duplicates. "
                    "Use --replace only if you intend to replace all rows."
                )

    # Creates the table if it does not exist; appends the dataset.
    dataframe.to_sql(
        name="medicines",
        con=engine,
        schema="public",
        if_exists="append",
        index=False,
        chunksize=1000,
        method="multi",
    )

    with engine.connect() as connection:
        final_count = connection.execute(
            text("SELECT COUNT(*) FROM public.medicines")
        ).scalar_one()

    print(f"Import completed. Rows in public.medicines: {final_count}")


if __name__ == "__main__":
    main()
