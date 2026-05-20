"""
SchemaPilot - Database Schema Extractor
Extracts schema information from various database types.
"""

import os
import sqlite3
from typing import Optional, List

from .models import SchemaSnapshot, Table, Column, Index, ForeignKey


class SchemaExtractor:
    """Base class for database schema extraction."""

    def __init__(self, connection_string: str):
        self.connection_string = connection_string

    def extract(self) -> SchemaSnapshot:
        raise NotImplementedError

    def test_connection(self) -> bool:
        raise NotImplementedError


class SQLiteExtractor(SchemaExtractor):
    """Schema extractor for SQLite databases."""

    def __init__(self, connection_string: str):
        super().__init__(connection_string)
        # Extract file path from sqlite:///path or sqlite://path or just path
        self.db_path = connection_string
        for prefix in ("sqlite:///", "sqlite://", "sqlite:"):
            if self.db_path.startswith(prefix):
                self.db_path = self.db_path[len(prefix):]
                break

    def test_connection(self) -> bool:
        return os.path.exists(self.db_path)

    def extract(self) -> SchemaSnapshot:
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(f"SQLite database not found: {self.db_path}")

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            tables = self._extract_tables(conn)
            return SchemaSnapshot(
                database=os.path.basename(self.db_path),
                dialect="sqlite",
                tables=tables,
            )
        finally:
            conn.close()

    def _extract_tables(self, conn: sqlite3.Connection) -> List[Table]:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
        table_names = [row[0] for row in cursor.fetchall()]
        tables = []

        for table_name in table_names:
            columns = self._extract_columns(conn, table_name)
            indexes = self._extract_indexes(conn, table_name)
            foreign_keys = self._extract_foreign_keys(conn, table_name)
            row_count = self._get_row_count(conn, table_name)

            tables.append(Table(
                name=table_name,
                columns=columns,
                indexes=indexes,
                foreign_keys=foreign_keys,
                row_count=row_count,
            ))

        return tables

    def _extract_columns(self, conn: sqlite3.Connection, table_name: str) -> List[Column]:
        cursor = conn.cursor()
        cursor.execute(f"PRAGMA table_info('{table_name}')")
        columns = []

        # Get primary key info
        cursor.execute(f"PRAGMA table_xinfo('{table_name}')")
        pk_cols = set()
        try:
            cursor.execute(f"PRAGMA table_xinfo('{table_name}')")
            for row in cursor.fetchall():
                if row[5]:  # pk field
                    pk_cols.add(row[1])
        except sqlite3.OperationalError:
            pass

        cursor.execute(f"PRAGMA table_info('{table_name}')")
        for row in cursor.fetchall():
            col = Column(
                name=row[1],
                data_type=row[2].upper() if row[2] else "NULL",
                nullable=row[3] == 0,  # notnull flag: 0 = nullable
                default_value=str(row[4]) if row[4] is not None else None,
                is_primary_key=row[5] > 0,
                ordinal_position=row[0],
            )
            # Parse type for max_length
            dtype = row[2].upper() if row[2] else ""
            if "(" in dtype:
                base_type = dtype.split("(")[0]
                try:
                    length = int(dtype.split("(")[1].split(")")[0])
                    col.data_type = base_type
                    col.max_length = length
                except (ValueError, IndexError):
                    col.data_type = dtype
            columns.append(col)

        return columns

    def _extract_indexes(self, conn: sqlite3.Connection, table_name: str) -> List[Index]:
        cursor = conn.cursor()
        cursor.execute(f"PRAGMA index_list('{table_name}')")
        indexes = []

        for row in cursor.fetchall():
            idx_name = row[1]
            is_unique = bool(row[2])

            # Skip auto-indexes created by SQLite for primary keys
            if idx_name.startswith("sqlite_autoindex_"):
                continue

            cursor.execute(f"PRAGMA index_info('{idx_name}')")
            idx_columns = [r[2] for r in cursor.fetchall()]

            indexes.append(Index(
                name=idx_name,
                columns=idx_columns,
                is_unique=is_unique,
            ))

        return indexes

    def _extract_foreign_keys(self, conn: sqlite3.Connection, table_name: str) -> List[ForeignKey]:
        cursor = conn.cursor()
        cursor.execute(f"PRAGMA foreign_key_list('{table_name}')")
        fks = []
        seen = set()

        for row in cursor.fetchall():
            fk_id = row[0]
            if fk_id in seen:
                continue
            seen.add(fk_id)

            fks.append(ForeignKey(
                name=f"fk_{table_name}_{row[3]}_{fk_id}",
                columns=[row[3]],
                ref_table=row[2],
                ref_columns=[row[4]],
                on_delete=row[6] or "RESTRICT",
                on_update=row[5] or "RESTRICT",
            ))

        return fks

    def _get_row_count(self, conn: sqlite3.Connection, table_name: str) -> int:
        try:
            cursor = conn.cursor()
            cursor.execute(f"SELECT COUNT(*) FROM '{table_name}'")
            return cursor.fetchone()[0]
        except sqlite3.OperationalError:
            return 0


class MySQLExtractor(SchemaExtractor):
    """Schema extractor for MySQL databases (requires mysql-connector or pymysql)."""

    def test_connection(self) -> bool:
        try:
            import pymysql
            conn = pymysql.connect(
                **self._parse_connection()
            )
            conn.close()
            return True
        except Exception:
            return False

    def _parse_connection(self) -> dict:
        """Parse connection string into pymysql kwargs."""
        # mysql://user:pass@host:port/database
        cs = self.connection_string.replace("mysql://", "")
        user_pass, host_db = cs.rsplit("@", 1)
        username, password = user_pass.split(":", 1)
        host_port, database = host_db.split("/", 1)
        if ":" in host_port:
            host, port = host_port.split(":", 1)
            port = int(port)
        else:
            host = host_port
            port = 3306
        return {"host": host, "port": port, "user": username, "password": password, "database": database}

    def extract(self) -> SchemaSnapshot:
        try:
            import pymysql
        except ImportError:
            raise ImportError("MySQL support requires 'pymysql'. Install with: pip install pymysql")

        kwargs = self._parse_connection()
        database = kwargs.pop("database")
        conn = pymysql.connect(**kwargs, database=database)
        try:
            tables = self._extract_tables(conn, database)
            return SchemaSnapshot(
                database=database,
                dialect="mysql",
                tables=tables,
            )
        finally:
            conn.close()

    def _extract_tables(self, conn, database: str) -> List[Table]:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT TABLE_NAME, TABLE_COMMENT FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE' ORDER BY TABLE_NAME",
            (database,)
        )
        tables = []
        for row in cursor.fetchall():
            table_name = row[0]
            comment = row[1]
            columns = self._extract_columns(cursor, database, table_name)
            indexes = self._extract_indexes(cursor, database, table_name)
            foreign_keys = self._extract_foreign_keys(cursor, database, table_name)
            tables.append(Table(name=table_name, columns=columns, indexes=indexes,
                                foreign_keys=foreign_keys, comment=comment))
        return tables

    def _extract_columns(self, cursor, database: str, table_name: str) -> List[Column]:
        cursor.execute(
            "SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_DEFAULT, COLUMN_KEY, "
            "COLUMN_TYPE, ORDINAL_POSITION, CHARACTER_MAXIMUM_LENGTH, EXTRA, COLUMN_COMMENT "
            "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s "
            "ORDER BY ORDINAL_POSITION",
            (database, table_name)
        )
        columns = []
        for row in cursor.fetchall():
            col = Column(
                name=row[0],
                data_type=row[1].upper(),
                nullable=row[2] == "YES",
                default_value=str(row[3]) if row[3] is not None else None,
                is_primary_key=row[4] == "PRI",
                is_unique=row[4] == "UNI",
                is_auto_increment="auto_increment" in (row[8] or "").lower(),
                max_length=row[7],
                comment=row[9],
                ordinal_position=row[6],
            )
            columns.append(col)
        return columns

    def _extract_indexes(self, cursor, database: str, table_name: str) -> List[Index]:
        cursor.execute(
            "SELECT INDEX_NAME, COLUMN_NAME, NON_UNIQUE FROM information_schema.STATISTICS "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s ORDER BY INDEX_NAME, SEQ_IN_INDEX",
            (database, table_name)
        )
        idx_map = {}
        for row in cursor.fetchall():
            idx_name = row[0]
            if idx_name == "PRIMARY":
                continue
            if idx_name not in idx_map:
                idx_map[idx_name] = {"columns": [], "unique": not row[2]}
            idx_map[idx_name]["columns"].append(row[1])
        return [Index(name=n, columns=d["columns"], is_unique=d["unique"]) for n, d in idx_map.items()]

    def _extract_foreign_keys(self, cursor, database: str, table_name: str) -> List[ForeignKey]:
        cursor.execute(
            "SELECT CONSTRAINT_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME "
            "FROM information_schema.KEY_COLUMN_USAGE "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND REFERENCED_TABLE_NAME IS NOT NULL",
            (database, table_name)
        )
        fk_map = {}
        for row in cursor.fetchall():
            name = row[0]
            if name not in fk_map:
                fk_map[name] = {"columns": [], "ref_table": row[2], "ref_columns": []}
            fk_map[name]["columns"].append(row[1])
            fk_map[name]["ref_columns"].append(row[3])
        return [ForeignKey(name=n, columns=d["columns"], ref_table=d["ref_table"],
                           ref_columns=d["ref_columns"]) for n, d in fk_map.items()]


class PostgreSQLExtractor(SchemaExtractor):
    """Schema extractor for PostgreSQL databases (requires psycopg2)."""

    def test_connection(self) -> bool:
        try:
            import psycopg2
            conn = psycopg2.connect(self.connection_string)
            conn.close()
            return True
        except Exception:
            return False

    def extract(self) -> SchemaSnapshot:
        try:
            import psycopg2
        except ImportError:
            raise ImportError("PostgreSQL support requires 'psycopg2'. Install with: pip install psycopg2-binary")

        conn = psycopg2.connect(self.connection_string)
        try:
            tables = self._extract_tables(conn)
            db_name = self._get_db_name()
            return SchemaSnapshot(
                database=db_name,
                dialect="postgresql",
                tables=tables,
            )
        finally:
            conn.close()

    def _get_db_name(self) -> str:
        try:
            parts = self.connection_string.split("/")
            return parts[-1].split("?")[0]
        except (IndexError, ValueError):
            return "unknown"

    def _extract_tables(self, conn) -> List[Table]:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT table_name, obj_description((quote_ident(table_schema)||'.'||quote_ident(table_name))::regclass) "
            "FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY table_name"
        )
        tables = []
        for row in cursor.fetchall():
            table_name = row[0]
            columns = self._extract_columns(cursor, table_name)
            indexes = self._extract_indexes(cursor, table_name)
            foreign_keys = self._extract_foreign_keys(cursor, table_name)
            tables.append(Table(name=table_name, columns=columns, indexes=indexes, foreign_keys=foreign_keys))
        return tables

    def _extract_columns(self, cursor, table_name: str) -> List[Column]:
        cursor.execute(
            "SELECT column_name, data_type, is_nullable, column_default, "
            "character_maximum_length, ordinal_position, udt_name "
            "FROM information_schema.columns WHERE table_name = %s AND table_schema = 'public' "
            "ORDER BY ordinal_position",
            (table_name,)
        )
        columns = []
        for row in cursor.fetchall():
            col = Column(
                name=row[0],
                data_type=(row[6] or row[1]).upper(),
                nullable=row[2] == "YES",
                default_value=str(row[3]) if row[3] is not None else None,
                is_primary_key=False,  # Will be set separately
                max_length=row[4],
                ordinal_position=row[5],
            )
            columns.append(col)

        # Get primary key columns
        cursor.execute(
            "SELECT a.attname FROM pg_index i "
            "JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey) "
            "JOIN pg_class c ON c.oid = i.indrelid "
            "WHERE c.relname = %s AND i.indisprimary",
            (table_name,)
        )
        pk_cols = {r[0] for r in cursor.fetchall()}
        for col in columns:
            if col.name in pk_cols:
                col.is_primary_key = True

        return columns

    def _extract_indexes(self, cursor, table_name: str) -> List[Index]:
        cursor.execute(
            "SELECT indexname, indexdef FROM pg_indexes WHERE tablename = %s AND schemaname = 'public'",
            (table_name,)
        )
        indexes = []
        for row in cursor.fetchall():
            idx_name = row[0]
            idx_def = row[1]
            is_unique = "UNIQUE" in idx_def.upper()
            # Extract column names from index definition
            import re
            match = re.search(r'\(([^)]+)\)', idx_def)
            idx_columns = []
            if match:
                idx_columns = [c.strip().strip('"') for c in match.group(1).split(",")]
            if not idx_name.endswith("_pkey"):
                indexes.append(Index(name=idx_name, columns=idx_columns, is_unique=is_unique))
        return indexes

    def _extract_foreign_keys(self, cursor, table_name: str) -> List[ForeignKey]:
        cursor.execute(
            "SELECT tc.constraint_name, kcu.column_name, ccu.table_name, ccu.column_name "
            "FROM information_schema.table_constraints tc "
            "JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name "
            "JOIN information_schema.constraint_column_usage ccu ON tc.constraint_name = ccu.constraint_name "
            "WHERE tc.table_name = %s AND tc.constraint_type = 'FOREIGN KEY'",
            (table_name,)
        )
        fk_map = {}
        for row in cursor.fetchall():
            name = row[0]
            if name not in fk_map:
                fk_map[name] = {"columns": [], "ref_table": row[2], "ref_columns": []}
            fk_map[name]["columns"].append(row[1])
            fk_map[name]["ref_columns"].append(row[3])
        return [ForeignKey(name=n, columns=d["columns"], ref_table=d["ref_table"],
                           ref_columns=d["ref_columns"]) for n, d in fk_map.items()]


def get_extractor(connection_string: str, dialect: Optional[str] = None) -> SchemaExtractor:
    """Factory function to get the appropriate schema extractor."""
    if dialect is None:
        if connection_string.startswith("sqlite"):
            dialect = "sqlite"
        elif connection_string.startswith("mysql"):
            dialect = "mysql"
        elif connection_string.startswith("postgresql") or connection_string.startswith("postgres"):
            dialect = "postgresql"
        else:
            # Default to SQLite
            dialect = "sqlite"

    extractors = {
        "sqlite": SQLiteExtractor,
        "mysql": MySQLExtractor,
        "postgresql": PostgreSQLExtractor,
    }

    extractor_class = extractors.get(dialect)
    if not extractor_class:
        raise ValueError(f"Unsupported database dialect: {dialect}")

    return extractor_class(connection_string)
