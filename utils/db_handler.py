import psycopg2
from typing import Iterable, List, Tuple
from utils.logger import setup_logger

logger = setup_logger("db_handler")


class DBHandler:
    """
    Database access layer that replaces the ExcelHandler.

    Purpose:
    --------
    Provides an interface to query service and subscription data stored
    in PostgreSQL, while preserving the original Excel-based logic.

    Mapping:
    --------
    Excel sheet        -> source_sheet column
    Service_ID lookup  -> service_id column
    Sub-Identifier     -> originating_address column
    """

    def __init__(self, connection_string: str):
        """
        Initialize database connection.

        Args:
            connection_string (str): PostgreSQL connection string.
        """
        self.conn = psycopg2.connect(connection_string)
        self.conn.autocommit = True
        logger.info("Connected to PostgreSQL")

    def fetch_all(self, query: str, params: Tuple = ()) -> List[Tuple]:
        """
        Execute a query and return all results.

        Args:
            query (str): SQL query string.
            params (tuple): Query parameters.

        Returns:
            List[Tuple]: Query results.
        """
        with self.conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()

    def sheet_names(self) -> List[str]:
        """
        Retrieve distinct source sheet names.

        Returns:
            List[str]: List of sheet names (source_sheet values).
        """
        query = """
            SELECT DISTINCT source_sheet
            FROM service_subscriptions
            WHERE source_sheet IS NOT NULL
            ORDER BY source_sheet;
        """
        rows = self.fetch_all(query)
        return [row[0] for row in rows]

    def find_service_codes(self, sheet_name: str, service_id: str) -> List[str]:
        """
        Retrieve codes for a specific Service_ID within a given sheet.

        Args:
            sheet_name (str): Source sheet name.
            service_id (str): Service identifier.

        Returns:
            List[str]: List of originating addresses (codes).
        """
        normalized_service = str(service_id).strip()

        if not normalized_service.lower().startswith("service_"):
            normalized_service = f"Service_{normalized_service}"

        query = """
            SELECT DISTINCT originating_address
            FROM service_subscriptions
            WHERE source_sheet = %s
              AND LOWER(service_id) = LOWER(%s)
              AND originating_address IS NOT NULL
            ORDER BY originating_address;
        """

        rows = self.fetch_all(query, (sheet_name, normalized_service))
        codes = [str(row[0]).strip() for row in rows if row[0]]

        logger.info(
            "Extracted %d code(s) for %s from source sheet '%s'.",
            len(codes),
            normalized_service,
            sheet_name,
        )

        return codes

    def extract_all_codes(self, sheet_name: str) -> List[str]:
        """
        Retrieve all codes from a specific sheet.

        Args:
            sheet_name (str): Source sheet name.

        Returns:
            List[str]: List of all originating addresses.
        """
        query = """
            SELECT DISTINCT originating_address
            FROM service_subscriptions
            WHERE source_sheet = %s
              AND originating_address IS NOT NULL
            ORDER BY originating_address;
        """

        rows = self.fetch_all(query, (sheet_name,))
        return [str(row[0]).strip() for row in rows if row[0]]

    @staticmethod
    def clean_codes(codes: Iterable[str]) -> List[str]:
        """
        Clean raw codes by removing unwanted characters.

        Rules:
        ------
        - Remove '?', spaces, and hyphens
        - Ignore empty values

        Args:
            codes (Iterable[str]): Raw codes.

        Returns:
            List[str]: Cleaned codes.
        """
        cleaned = []
        for raw in codes:
            s = str(raw).strip()
            if not s:
                continue

            s = s.replace("?", "").replace(" ", "").replace("-", "")
            if s:
                cleaned.append(s)

        return cleaned

    @staticmethod
    def format_action_lines(codes: Iterable[str], username: str) -> List[str]:
        """
        Format codes into gateway action lines.

        Args:
            codes (Iterable[str]): Cleaned codes.
            username (str): Destination username.

        Returns:
            List[str]: Formatted script lines.
        """
        lines: List[str] = []
        username = username.replace('"', "").replace("'", "")

        for code in codes:
            line = (
                f'{{ "?.?.{code}" }}  : Actions '
                f'SET_DEST_LA("{username}"),SET_ESME_GROUP(SAG_GROUP_1, A_ADDR)'
            )
            lines.append(line)

        return lines

    def close(self):
        """
        Close the database connection.
        """
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")