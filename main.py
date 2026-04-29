import os
from pathlib import Path
from typing import Dict, List, Tuple

from dotenv import load_dotenv

from utils.db_handler import DBHandler
from utils.file_writer import FileWriter
from utils.logger import setup_logger
from utils.premium_rated_codes_generator import generate_premium_code_files
from utils.service_summary import generate_service_files


logger = setup_logger("main")


def display_menu(options: List[str]) -> None:
    """
    Display a numbered menu of available options.
    """
    for index, option in enumerate(options, start=1):
        print(f"{index}. {option}")
    print()


def parse_indices(raw: str, max_index: int) -> List[int]:
    """
    Parse comma-separated user selections into zero-based indices.

    Args:
        raw: User input such as '1,3' or 'all'.
        max_index: Total number of available options.

    Returns:
        List of zero-based selected indices.
    """
    raw = raw.strip().lower()

    if raw == "all":
        return list(range(max_index))

    indices = []

    for part in [p.strip() for p in raw.split(",") if p.strip()]:
        if not part.isdigit():
            raise ValueError("Selections must be numbers or 'all'.")

        index = int(part) - 1

        if index < 0 or index >= max_index:
            raise IndexError("Selection out of range.")

        indices.append(index)

    return indices


def input_service_ids() -> List[str]:
    """
    Prompt the user for one or more Service_ID values.

    Returns:
        List of Service_ID values entered by the user.
    """
    raw = input(
        "Enter one or more Service_IDs (comma-separated, leave blank to skip): "
    ).strip()

    return [service_id.strip() for service_id in raw.split(",") if service_id.strip()]


def load_database_url() -> str:
    """
    Load the PostgreSQL connection string from the .env file.

    Returns:
        Database connection string.

    Raises:
        ValueError: If DATABASE_URL is missing.
    """
    load_dotenv()

    db_url = os.getenv("DATABASE_URL")

    if not db_url:
        raise ValueError("DATABASE_URL not found in .env file.")

    return db_url


def main() -> None:
    """
    Run the PostgreSQL-backed telecom ETL script generator.
    """
    logger.info("PostgreSQL Service Script Generator started")

    print("=" * 80)
    print("Telecom ETL Generator - PostgreSQL Neon Version")
    print("=" * 80)

    db_url = load_database_url()

    try:
        handler = DBHandler(db_url)
        writer = FileWriter(output_dir="output")

        # Load source sheets from the database.
        source_sheets = handler.sheet_names()

        if not source_sheets:
            print("No source sheets found in database.")
            return

        print("\nAvailable Source Sheets:")
        display_menu(source_sheets)

        # Select one or more source sheets.
        while True:
            selection = input("Select source sheets (e.g. 1,3) or 'all': ").strip()

            try:
                selected_indices = parse_indices(selection, len(source_sheets))
                selected_sheets = [source_sheets[index] for index in selected_indices]
                break
            except (ValueError, IndexError) as error:
                print(f"{error} Please try again.")

        print(f"\nSelected Source Sheets: {', '.join(selected_sheets)}")

        # Collect Service_ID values and destination usernames.
        service_ids = input_service_ids()
        service_usernames: Dict[str, str] = {}
        generate_scripts = bool(service_ids)

        if generate_scripts:
            for service_id in service_ids:
                username = input(
                    f"Enter destination username for Service_ID {service_id}: "
                ).strip()

                while not username:
                    username = input("Username cannot be empty. Enter username: ").strip()

                service_usernames[service_id] = username
        else:
            print("\nNo Service_IDs provided. Script generation skipped.")
            logger.info("No Service_IDs provided by user.")

        # Preview matching records before generating output files.
        summary_table: List[Tuple[str, str, str, int]] = []

        if generate_scripts:
            print("\nScanning database...\n")

            for sheet_name in selected_sheets:
                for service_id, username in service_usernames.items():
                    codes = handler.find_service_codes(sheet_name, service_id)
                    count = len(codes)

                    summary_table.append((sheet_name, service_id, username, count))

                    print(
                        f"Sheet: {sheet_name:<20} "
                        f"| Service_{service_id:<6} "
                        f"| User: {username:<15} "
                        f"| Codes: {count}"
                    )

        # Confirm script generation.
        if generate_scripts:
            confirm = input("\nProceed with script generation? (y/n): ").strip().lower()

            if confirm != "y":
                generate_scripts = False
                print("Script generation cancelled by user.")

        script_contents: Dict[Tuple[str, str], List[str]] = {}

        # Generate individual script files per source sheet and Service_ID.
        if generate_scripts:
            for sheet_name, service_id, username, count in summary_table:
                if count == 0:
                    continue

                codes = handler.find_service_codes(sheet_name, service_id)
                cleaned_codes = handler.clean_codes(codes)
                action_lines = handler.format_action_lines(cleaned_codes, username)

                filename = f"{sheet_name}_{service_id}_script.txt".replace(" ", "_")
                output_path = Path("output") / filename

                writer.write_text_file(output_path, action_lines)
                script_contents[(sheet_name, service_id)] = action_lines

                print(f"Generated {len(action_lines)} lines -> {filename}")

            print("\nGenerating consolidated service summary files...\n")

            generate_service_files(
                summary_table,
                service_usernames,
                script_contents,
                output_dir="output",
            )

        # Generate optional premium short/long code files.
        confirm_premium = input("\nGenerate Premium Code files? (y/n): ").strip().lower()

        if confirm_premium == "y" and service_ids:
            premium_script_contents: Dict[Tuple[str, str], List[str]] = {}

            for sheet_name in selected_sheets:
                for service_id in service_ids:
                    codes = handler.find_service_codes(sheet_name, service_id)

                    if not codes:
                        continue

                    cleaned_codes = handler.clean_codes(codes)
                    username = service_usernames.get(service_id, "PREMIUM")
                    action_lines = handler.format_action_lines(cleaned_codes, username)

                    premium_script_contents[(sheet_name, service_id)] = action_lines

            if premium_script_contents:
                generate_premium_code_files(
                    premium_script_contents,
                    writer,
                    output_dir="output",
                )
                print("Premium code files generated.")
            else:
                print("No premium codes found.")

    except Exception as exc:
        logger.exception("Unhandled exception: %s", exc)
        print("Unexpected error occurred. Check logs/activity.log for details.")

    finally:
        if "handler" in locals():
            handler.close()


if __name__ == "__main__":
    main()