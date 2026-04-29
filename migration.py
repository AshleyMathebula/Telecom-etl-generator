import os
from typing import List, Set, Tuple

from dotenv import load_dotenv
from psycopg2.extras import execute_values

from utils.db_handler import DBHandler
from utils.excel_handler import ExcelHandler
from utils.logger import setup_logger


logger = setup_logger("migration")

EXCEL_PATH = "data/MO_Connection Database.xlsx"


def load_database_url() -> str:
    """
    Load the PostgreSQL connection string from the .env file.

    Returns:
        Database connection string.

    Raises:
        ValueError: If DATABASE_URL is missing.
    """
    load_dotenv()

    connection_string = os.getenv("DATABASE_URL")

    if not connection_string:
        raise ValueError("DATABASE_URL not found in .env file.")

    return connection_string


def normalize_columns(df):
    """
    Normalize Excel column names for consistent matching.

    Examples:
        'Service ID'      -> 'service_id'
        'Sub-Identifier'  -> 'sub_identifier'
    """
    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
        .str.replace("-", "_")
    )

    return df


def main() -> None:
    """
    Migrate service subscription data from Excel into PostgreSQL.
    """
    connection_string = load_database_url()

    excel = ExcelHandler(EXCEL_PATH)
    db = DBHandler(connection_string)

    all_services: Set[str] = set()
    all_subscriptions: List[Tuple[str, str, str]] = []

    total_rows_seen = 0
    total_skipped = 0

    try:
        logger.info("Starting Excel to PostgreSQL batch migration")

        for sheet_name in excel.sheet_names():
            print(f"\nReading sheet: {sheet_name}")

            df = excel._excel.parse(sheet_name)
            df = normalize_columns(df)

            print(f"Rows in sheet: {len(df)}")
            print(f"Columns: {df.columns.tolist()}")

            service_col = next(
                (col for col in df.columns if "service" in col and "id" in col),
                None,
            )
            address_col = next(
                (col for col in df.columns if "sub" in col and "identifier" in col),
                None,
            )

            if not service_col or not address_col:
                print(f"Skipping {sheet_name}: required columns not found.")
                continue

            sheet_inserted = 0
            sheet_skipped = 0

            for _, row in df.iterrows():
                total_rows_seen += 1

                service = str(row[service_col]).strip()
                address = str(row[address_col]).strip()

                if not service or service.lower() == "nan":
                    sheet_skipped += 1
                    total_skipped += 1
                    continue

                if not address or address.lower() == "nan":
                    sheet_skipped += 1
                    total_skipped += 1
                    continue

                all_services.add(service)
                all_subscriptions.append((service, address, sheet_name))
                sheet_inserted += 1

            print(f"Inserted from {sheet_name}: {sheet_inserted}")
            print(f"Skipped from {sheet_name}: {sheet_skipped}")
            print(f"Collected rows so far: {len(all_subscriptions)}")

        with db.conn.cursor() as cur:
            print("\nInserting services...")
            execute_values(
                cur,
                """
                INSERT INTO services(service_id)
                VALUES %s
                ON CONFLICT DO NOTHING;
                """,
                [(service,) for service in all_services],
                page_size=1000,
            )

            print("Inserting subscriptions...")
            execute_values(
                cur,
                """
                INSERT INTO service_subscriptions
                (service_id, originating_address, source_sheet)
                VALUES %s
                ON CONFLICT (service_id, originating_address, source_sheet)
                DO NOTHING;
                """,
                all_subscriptions,
                page_size=1000,
            )

        db.conn.commit()

        print("\nMigration complete.")
        print(f"Rows seen in Excel: {total_rows_seen}")
        print(f"Rows skipped: {total_skipped}")
        print(f"Services collected: {len(all_services)}")
        print(f"Subscriptions collected: {len(all_subscriptions)}")

    except Exception as error:
        try:
            db.conn.rollback()
        except Exception:
            pass

        logger.exception("Migration failed")
        print(f"Migration failed: {error}")

    finally:
        db.close()


if __name__ == "__main__":
    main()