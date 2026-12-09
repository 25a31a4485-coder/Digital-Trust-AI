"""MySQL connection pool and parameterized query helpers.

IMPORTANT: Never silently fall back to SQLite or JSON storage if MySQL is unavailable.
"""

from contextlib import contextmanager
import logging
from typing import Any, Dict, Generator, Iterable, List, Optional, Tuple

import mysql.connector
from mysql.connector import Error as MySQLError
from mysql.connector.pooling import MySQLConnectionPool

from backend.config import get_settings, load_project_dotenv

logger = logging.getLogger("digital_trust.database")

REQUIRED_TABLES = [
    "users",
    "user_sessions",
    "scans",
    "scan_results",
    "news_analysis",
    "audio_analysis",
    "link_analysis",
    "media_analysis",
    "qr_analysis",
    "fact_check_evidence",
    "ai_explanations",
    "community_reports",
    "threat_database",
    "student_scam_analysis",
    "chat_history",
    "user_feedback",
    "admin_users",
    "audit_logs",
]


class DatabaseUnavailableError(RuntimeError):
    """Raised when MySQL is unreachable, misconfigured, or schema is missing."""


class DatabaseManager:
    """Manages MySQL connection pooling and parameterized queries."""

    def __init__(self) -> None:
        self._pool: Optional[MySQLConnectionPool] = None
        self._last_error: Optional[str] = None

    def _build_config(self) -> Dict[str, Any]:
        settings = get_settings()
        return {
            "host": settings.MYSQL_HOST,
            "port": settings.MYSQL_PORT,
            "user": settings.MYSQL_USER,
            "password": settings.MYSQL_PASSWORD,
            "database": settings.MYSQL_DATABASE,
            "charset": "utf8mb4",
            "collation": "utf8mb4_unicode_ci",
            "autocommit": False,
            "connection_timeout": 5,
        }

    def init_pool(self) -> None:
        load_project_dotenv()
        get_settings.cache_clear()
        settings = get_settings()
        diag = settings.mysql_config_diagnostics()
        if not diag["env_file_exists"]:
            self._pool = None
            self._last_error = (
                f"No .env file found at {diag['env_file_path']}. "
                "Copy .env.example to .env and configure your MySQL credentials."
            )
            logger.error(self._last_error)
            return
        if not diag["mysql_password_configured"]:
            self._pool = None
            self._last_error = (
                f"MYSQL_PASSWORD is empty or still uses the placeholder in {diag['env_file_path']}. "
                "Set your actual MySQL password in .env."
            )
            logger.error(self._last_error)
            return
        try:
            cfg = self._build_config()
            self._pool = MySQLConnectionPool(
                pool_name="digital_trust_pool",
                pool_size=max(2, min(settings.MYSQL_POOL_SIZE, 32)),
                pool_reset_session=True,
                **cfg,
            )
            self._last_error = None
            logger.info(
                "MySQL connection pool initialized for %s@%s:%s/%s",
                settings.MYSQL_USER,
                settings.MYSQL_HOST,
                settings.MYSQL_PORT,
                settings.MYSQL_DATABASE,
            )
        except MySQLError as exc:
            self._pool = None
            self._last_error = str(exc)
            logger.error("Failed to initialize MySQL connection pool: %s", exc)

    def reset_pool(self) -> None:
        self._pool = None
        self._last_error = None
        get_settings.cache_clear()

    @contextmanager
    def get_connection(self) -> Generator[Any, None, None]:
        if self._pool is None:
            self.init_pool()
        if self._pool is None:
            settings = get_settings()
            raise DatabaseUnavailableError(
                "MySQL database is unavailable. Verify MySQL Server 8.0 is running on "
                f"{settings.MYSQL_HOST}:{settings.MYSQL_PORT}, database '{settings.MYSQL_DATABASE}' "
                "exists (run database/schema.sql), and MYSQL_USER / MYSQL_PASSWORD in .env are valid. "
                f"Underlying error: {self._last_error or 'connection failed'}"
            )
        conn = None
        try:
            conn = self._pool.get_connection()
            yield conn
        except MySQLError as exc:
            raise DatabaseUnavailableError(
                f"MySQL query/connection error: {exc}. Ensure MySQL is running and schema.sql has been applied."
            ) from exc
        finally:
            if conn is not None:
                try:
                    conn.close()
                except MySQLError:
                    pass

    def execute(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(query, params or ())
                conn.commit()
                return int(cursor.lastrowid or cursor.rowcount)
            except Exception:
                conn.rollback()
                raise
            finally:
                cursor.close()

    def execute_many(self, query: str, seq_params: Iterable[Tuple[Any, ...]]) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.executemany(query, list(seq_params))
                conn.commit()
                return int(cursor.rowcount)
            except Exception:
                conn.rollback()
                raise
            finally:
                cursor.close()

    def fetch_one(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(query, params or ())
                return cursor.fetchone()
            finally:
                cursor.close()

    def fetch_all(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(query, params or ())
                return list(cursor.fetchall())
            finally:
                cursor.close()

    def check_health(self) -> Dict[str, Any]:
        settings = get_settings()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                try:
                    cursor.execute("SELECT VERSION()")
                    version_row = cursor.fetchone()
                    mysql_version = version_row[0] if version_row else "unknown"

                    cursor.execute(
                        "SELECT table_name FROM information_schema.tables WHERE table_schema = %s",
                        (settings.MYSQL_DATABASE,),
                    )
                    existing_tables = {row[0] for row in cursor.fetchall()}
                finally:
                    cursor.close()

            missing = [t for t in REQUIRED_TABLES if t not in existing_tables]
            return {
                "connected": True,
                "database": settings.MYSQL_DATABASE,
                "host": settings.MYSQL_HOST,
                "port": settings.MYSQL_PORT,
                "mysql_version": mysql_version,
                "tables_found": len(existing_tables),
                "required_tables_count": len(REQUIRED_TABLES),
                "missing_tables": missing,
                "schema_ready": len(missing) == 0,
                "setup_instructions": (
                    None
                    if not missing
                    else "Run database/schema.sql in MySQL to create missing tables."
                ),
            }
        except DatabaseUnavailableError as exc:
            return {
                "connected": False,
                "database": settings.MYSQL_DATABASE,
                "host": settings.MYSQL_HOST,
                "port": settings.MYSQL_PORT,
                "schema_ready": False,
                "error": str(exc),
                "setup_instructions": (
                    "1. Ensure MySQL80 service is running. "
                    "2. Create database and user from database/schema.sql. "
                    "3. Set MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE in .env."
                ),
            }


db = DatabaseManager()
