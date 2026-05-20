"""
SchemaPilot - Unit Tests
"""

import os
import sys
import json
import sqlite3
import tempfile
import unittest

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from schemapilot.models import Column, Index, ForeignKey, Table, SchemaSnapshot, DriftItem, DriftReport, MigrationDAG, MigrationNode
from schemapilot.config import SchemaPilotConfig, DatabaseConfig
from schemapilot.extractor import SQLiteExtractor, get_extractor
from schemapilot.detector import DriftDetector, MigrationGenerator
from schemapilot.formatter import format_report_table, format_report_json, format_health_report, format_migration_sql
from schemapilot.dashboard import render_dashboard


class TestColumn(unittest.TestCase):
    """Test Column model."""

    def test_fingerprint_same(self):
        col1 = Column(name="id", data_type="INTEGER", nullable=False, is_primary_key=True)
        col2 = Column(name="id", data_type="INTEGER", nullable=False, is_primary_key=True)
        self.assertEqual(col1.fingerprint(), col2.fingerprint())

    def test_fingerprint_different(self):
        col1 = Column(name="id", data_type="INTEGER", nullable=False)
        col2 = Column(name="id", data_type="TEXT", nullable=False)
        self.assertNotEqual(col1.fingerprint(), col2.fingerprint())

    def test_to_dict_from_dict(self):
        col = Column(name="name", data_type="VARCHAR", max_length=255, nullable=True)
        d = col.to_dict()
        col2 = Column.from_dict(d)
        self.assertEqual(col.name, col2.name)
        self.assertEqual(col.data_type, col2.data_type)
        self.assertEqual(col.max_length, col2.max_length)


class TestTable(unittest.TestCase):
    """Test Table model."""

    def test_fingerprint(self):
        table = Table(name="users", columns=[
            Column(name="id", data_type="INTEGER", is_primary_key=True),
            Column(name="name", data_type="TEXT"),
        ])
        fp = table.fingerprint()
        self.assertIsInstance(fp, str)
        self.assertTrue(len(fp) > 0)

    def test_get_column(self):
        table = Table(name="users", columns=[
            Column(name="id", data_type="INTEGER"),
            Column(name="name", data_type="TEXT"),
        ])
        col = table.get_column("name")
        self.assertIsNotNone(col)
        self.assertEqual(col.name, "name")

    def test_get_primary_key_columns(self):
        table = Table(name="users", columns=[
            Column(name="id", data_type="INTEGER", is_primary_key=True),
            Column(name="name", data_type="TEXT"),
        ])
        pks = table.get_primary_key_columns()
        self.assertEqual(len(pks), 1)
        self.assertEqual(pks[0].name, "id")


class TestSchemaSnapshot(unittest.TestCase):
    """Test SchemaSnapshot model."""

    def _create_snapshot(self):
        return SchemaSnapshot(
            database="test.db",
            dialect="sqlite",
            tables=[
                Table(name="users", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                    Column(name="name", data_type="TEXT"),
                    Column(name="email", data_type="TEXT", is_unique=True),
                ], indexes=[
                    Index(name="idx_email", columns=["email"], is_unique=True),
                ]),
                Table(name="posts", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                    Column(name="title", data_type="TEXT"),
                    Column(name="user_id", data_type="INTEGER"),
                ], foreign_keys=[
                    ForeignKey(name="fk_posts_user", columns=["user_id"], ref_table="users", ref_columns=["id"]),
                ]),
            ],
        )

    def test_compute_checksum(self):
        snap = self._create_snapshot()
        cs = snap.compute_checksum()
        self.assertIsInstance(cs, str)
        self.assertEqual(len(cs), 32)

    def test_checksum_stable(self):
        snap1 = self._create_snapshot()
        snap2 = self._create_snapshot()
        self.assertEqual(snap1.compute_checksum(), snap2.compute_checksum())

    def test_to_json_from_json(self):
        snap = self._create_snapshot()
        json_str = snap.to_json()
        snap2 = SchemaSnapshot.from_json(json_str)
        self.assertEqual(snap.database, snap2.database)
        self.assertEqual(len(snap.tables), len(snap2.tables))
        self.assertEqual(snap.tables[0].name, snap2.tables[0].name)

    def test_save_load(self):
        snap = self._create_snapshot()
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
            filepath = f.name
        try:
            snap.save(filepath)
            snap2 = SchemaSnapshot.load(filepath)
            self.assertEqual(snap.database, snap2.database)
            self.assertEqual(len(snap.tables), len(snap2.tables))
        finally:
            os.unlink(filepath)

    def test_get_table(self):
        snap = self._create_snapshot()
        t = snap.get_table("users")
        self.assertIsNotNone(t)
        self.assertEqual(t.name, "users")

    def test_table_names(self):
        snap = self._create_snapshot()
        names = snap.table_names()
        self.assertEqual(names, ["posts", "users"])


class TestSQLiteExtractor(unittest.TestCase):
    """Test SQLite schema extraction."""

    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE)")
        cursor.execute("CREATE TABLE posts (id INTEGER PRIMARY KEY, title TEXT, user_id INTEGER, FOREIGN KEY (user_id) REFERENCES users(id))")
        cursor.execute("CREATE INDEX idx_posts_user ON posts(user_id)")
        cursor.execute("INSERT INTO users (name, email) VALUES ('Alice', 'alice@example.com')")
        conn.commit()
        conn.close()

    def tearDown(self):
        os.close(self.db_fd)
        os.unlink(self.db_path)

    def test_extract(self):
        extractor = SQLiteExtractor(f"sqlite:///{self.db_path}")
        snapshot = extractor.extract()
        self.assertEqual(snapshot.dialect, "sqlite")
        self.assertEqual(len(snapshot.tables), 2)

        users = snapshot.get_table("users")
        self.assertIsNotNone(users)
        self.assertEqual(len(users.columns), 3)
        self.assertEqual(users.columns[0].name, "id")
        self.assertTrue(users.columns[0].is_primary_key)
        self.assertEqual(users.row_count, 1)

    def test_test_connection(self):
        extractor = SQLiteExtractor(f"sqlite:///{self.db_path}")
        self.assertTrue(extractor.test_connection())
        extractor2 = SQLiteExtractor("sqlite:///nonexistent.db")
        self.assertFalse(extractor2.test_connection())


class TestDriftDetector(unittest.TestCase):
    """Test drift detection."""

    def _make_baseline(self):
        return SchemaSnapshot(
            database="test.db", dialect="sqlite",
            tables=[
                Table(name="users", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                    Column(name="name", data_type="TEXT"),
                ]),
                Table(name="posts", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                    Column(name="title", data_type="TEXT"),
                ]),
            ],
        )

    def test_no_drift(self):
        baseline = self._make_baseline()
        target = self._make_baseline()
        detector = DriftDetector(baseline, target)
        report = detector.detect()
        self.assertEqual(len(report.drifts), 0)
        self.assertEqual(report.health_score, 100.0)

    def test_table_added(self):
        baseline = self._make_baseline()
        target = SchemaSnapshot(
            database="test.db", dialect="sqlite",
            tables=[
                Table(name="users", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                    Column(name="name", data_type="TEXT"),
                ]),
                Table(name="posts", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                    Column(name="title", data_type="TEXT"),
                ]),
                Table(name="comments", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                ]),
            ],
        )
        detector = DriftDetector(baseline, target)
        report = detector.detect()
        added = [d for d in report.drifts if d.change_type == "table_added"]
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0].table_name, "comments")

    def test_table_removed(self):
        baseline = self._make_baseline()
        target = SchemaSnapshot(
            database="test.db", dialect="sqlite",
            tables=[
                Table(name="users", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                    Column(name="name", data_type="TEXT"),
                ]),
            ],
        )
        detector = DriftDetector(baseline, target)
        report = detector.detect()
        removed = [d for d in report.drifts if d.change_type == "table_removed"]
        self.assertEqual(len(removed), 1)
        self.assertEqual(removed[0].table_name, "posts")
        self.assertEqual(removed[0].severity, "critical")

    def test_column_added(self):
        baseline = self._make_baseline()
        target = SchemaSnapshot(
            database="test.db", dialect="sqlite",
            tables=[
                Table(name="users", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                    Column(name="name", data_type="TEXT"),
                    Column(name="email", data_type="TEXT"),
                ]),
                Table(name="posts", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                    Column(name="title", data_type="TEXT"),
                ]),
            ],
        )
        detector = DriftDetector(baseline, target)
        report = detector.detect()
        added = [d for d in report.drifts if d.change_type == "column_added"]
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0].object_name, "email")

    def test_column_modified(self):
        baseline = self._make_baseline()
        target = SchemaSnapshot(
            database="test.db", dialect="sqlite",
            tables=[
                Table(name="users", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                    Column(name="name", data_type="VARCHAR", max_length=255),
                ]),
                Table(name="posts", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                    Column(name="title", data_type="TEXT"),
                ]),
            ],
        )
        detector = DriftDetector(baseline, target)
        report = detector.detect()
        modified = [d for d in report.drifts if d.change_type == "column_modified"]
        self.assertEqual(len(modified), 1)
        self.assertEqual(modified[0].object_name, "name")

    def test_health_score_decreases(self):
        baseline = self._make_baseline()
        target = SchemaSnapshot(
            database="test.db", dialect="sqlite",
            tables=[
                Table(name="users", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                ]),
            ],
        )
        detector = DriftDetector(baseline, target)
        report = detector.detect()
        self.assertLess(report.health_score, 100.0)


class TestMigrationGenerator(unittest.TestCase):
    """Test migration SQL generation."""

    def test_generate_simple(self):
        baseline = SchemaSnapshot(
            database="test.db", dialect="sqlite",
            tables=[Table(name="users", columns=[
                Column(name="id", data_type="INTEGER", is_primary_key=True),
            ])],
        )
        target = SchemaSnapshot(
            database="test.db", dialect="sqlite",
            tables=[
                Table(name="users", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                    Column(name="email", data_type="TEXT"),
                ]),
                Table(name="posts", columns=[
                    Column(name="id", data_type="INTEGER", is_primary_key=True),
                ]),
            ],
        )
        detector = DriftDetector(baseline, target)
        report = detector.detect()

        generator = MigrationGenerator("sqlite")
        dag = generator.generate(report)
        self.assertTrue(len(dag.nodes) > 0)

        sql = format_migration_sql(dag)
        self.assertIn("Add column", sql)

    def test_topological_sort(self):
        dag = MigrationDAG(nodes=[
            MigrationNode(migration_id="mig_002", description="B", sql="B;", dependencies=["mig_001"]),
            MigrationNode(migration_id="mig_001", description="A", sql="A;"),
            MigrationNode(migration_id="mig_003", description="C", sql="C;", dependencies=["mig_002"]),
        ])
        ordered = dag.topological_sort()
        ids = [n.migration_id for n in ordered]
        self.assertEqual(ids, ["mig_001", "mig_002", "mig_003"])


class TestFormatter(unittest.TestCase):
    """Test report formatting."""

    def test_format_table(self):
        report = DriftReport(
            baseline_checksum="abc123", target_checksum="def456",
            baseline_timestamp="2025-01-01", target_timestamp="2025-01-02",
            drifts=[],
        )
        output = format_report_table(report)
        self.assertIn("SchemaPilot", output)
        self.assertIn("No schema drift", output)

    def test_format_json(self):
        report = DriftReport(
            baseline_checksum="abc123", target_checksum="def456",
            baseline_timestamp="2025-01-01", target_timestamp="2025-01-02",
            drifts=[],
        )
        output = format_report_json(report)
        data = json.loads(output)
        self.assertEqual(data["baseline_checksum"], "abc123")

    def test_format_health(self):
        report = DriftReport(
            baseline_checksum="abc123", target_checksum="def456",
            baseline_timestamp="2025-01-01", target_timestamp="2025-01-02",
            drifts=[
                DriftItem(change_type="column_added", severity="info", table_name="users",
                         object_type="column", object_name="email",
                         description="Column 'email' added"),
            ],
        )
        output = format_health_report(report, detailed=True)
        self.assertIn("Health Report", output)


class TestConfig(unittest.TestCase):
    """Test configuration management."""

    def test_from_db_string_sqlite(self):
        config = SchemaPilotConfig.from_db_string("sqlite:///test.db")
        self.assertEqual(config.database.dialect, "sqlite")
        self.assertEqual(config.database.database, "test.db")

    def test_save_load(self):
        config = SchemaPilotConfig.from_db_string("sqlite:///test.db")
        with tempfile.NamedTemporaryFile(suffix=".yaml", delete=False, mode="w") as f:
            filepath = f.name
        try:
            config.save(filepath)
            config2 = SchemaPilotConfig.load(filepath)
            self.assertEqual(config2.database.dialect, "sqlite")
        finally:
            os.unlink(filepath)


class TestGetExtractor(unittest.TestCase):
    """Test extractor factory."""

    def test_sqlite(self):
        ext = get_extractor("sqlite:///test.db")
        self.assertIsInstance(ext, SQLiteExtractor)

    def test_auto_detect(self):
        ext = get_extractor("sqlite:///test.db")
        self.assertIsInstance(ext, SQLiteExtractor)


class TestDashboard(unittest.TestCase):
    """Test dashboard rendering."""

    def test_render_basic(self):
        output = render_dashboard()
        self.assertIn("SchemaPilot", output)

    def test_render_with_snapshot(self):
        snap = SchemaSnapshot(
            database="test.db", dialect="sqlite",
            tables=[Table(name="users", columns=[
                Column(name="id", data_type="INTEGER", is_primary_key=True),
            ])],
        )
        output = render_dashboard(snapshot=snap)
        self.assertIn("users", output)


if __name__ == "__main__":
    unittest.main()
