"""
SchemaPilot - CLI Command Handlers
"""

import os
import json
import sys
import sqlite3
from datetime import datetime
from typing import Optional

from .config import SchemaPilotConfig
from .extractor import get_extractor
from .detector import DriftDetector, MigrationGenerator
from .formatter import (
    format_report_table, format_report_json, format_report_yaml,
    format_migration_sql, format_health_report, format_history_table,
    Colors,
)
from .dashboard import render_dashboard, interactive_dashboard
from .models import SchemaSnapshot, DriftReport


def _load_config(args) -> SchemaPilotConfig:
    """Load configuration from file or defaults."""
    config_path = getattr(args, "config", "schemapilot.yaml")
    if os.path.exists(config_path):
        return SchemaPilotConfig.load(config_path)
    return SchemaPilotConfig()


def _ensure_dirs(config: SchemaPilotConfig):
    """Ensure required directories exist."""
    os.makedirs(config.snapshot.directory, exist_ok=True)
    os.makedirs(config.migration.directory, exist_ok=True)


def _get_latest_snapshot(config: SchemaPilotConfig) -> Optional[str]:
    """Get the latest snapshot file path."""
    snap_dir = config.snapshot.directory
    if not os.path.exists(snap_dir):
        return None
    files = [f for f in os.listdir(snap_dir) if f.endswith(".json")]
    if not files:
        return None
    files.sort(reverse=True)
    return os.path.join(snap_dir, files[0])


def _load_history(config: SchemaPilotConfig) -> list:
    """Load migration history."""
    history_file = os.path.join(config.migration.directory, "history.json")
    if os.path.exists(history_file):
        with open(history_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def _save_history(config: SchemaPilotConfig, history: list):
    """Save migration history."""
    os.makedirs(config.migration.directory, exist_ok=True)
    history_file = os.path.join(config.migration.directory, "history.json")
    with open(history_file, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def cmd_init(args) -> int:
    """Initialize SchemaPilot configuration."""
    db_string = args.db
    dialect = getattr(args, "dialect", None)
    output = getattr(args, "output", "schemapilot.yaml")

    config = SchemaPilotConfig.from_db_string(db_string, dialect)
    config.save(output)

    print(f"{Colors.GREEN}✅ SchemaPilot initialized successfully!{Colors.RESET}")
    print(f"  Config file: {output}")
    print(f"  Database:    {config.database.dialect} - {config.database.database or config.database.connection_string}")
    print(f"  Snapshots:   {config.snapshot.directory}")
    print(f"  Migrations:  {config.migration.directory}")
    return 0


def cmd_snapshot(args) -> int:
    """Capture current database schema snapshot."""
    config = _load_config(args)
    _ensure_dirs(config)

    extractor = get_extractor(config.database.get_connection_string(), config.database.dialect)

    if not extractor.test_connection():
        print(f"{Colors.RED}❌ Cannot connect to database: {config.database.database or config.database.connection_string}{Colors.RESET}")
        return 1

    snapshot = extractor.extract()
    label = getattr(args, "label", None)
    if label:
        snapshot.label = label

    # Save snapshot
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    label_suffix = f"_{label}" if label else ""
    filename = f"snapshot_{timestamp}{label_suffix}.json"
    filepath = os.path.join(config.snapshot.directory, filename)
    snapshot.save(filepath)

    print(f"{Colors.GREEN}✅ Schema snapshot captured!{Colors.RESET}")
    print(f"  Database: {snapshot.database} ({snapshot.dialect})")
    print(f"  Tables:   {len(snapshot.tables)}")
    print(f"  Checksum: {snapshot.compute_checksum()}")
    print(f"  Saved to: {filepath}")

    # Save to history
    history = _load_history(config)
    history.append({
        "timestamp": snapshot.timestamp,
        "type": "snapshot",
        "description": f"Snapshot: {len(snapshot.tables)} tables, checksum={snapshot.compute_checksum()[:16]}",
        "file": filepath,
    })
    _save_history(config, history)

    return 0


def cmd_diff(args) -> int:
    """Detect schema drift between snapshots."""
    config = _load_config(args)
    _ensure_dirs(config)

    extractor = get_extractor(config.database.get_connection_string(), config.database.dialect)

    # Load baseline
    baseline_path = getattr(args, "baseline", None)
    if baseline_path:
        baseline = SchemaSnapshot.load(baseline_path)
    else:
        latest = _get_latest_snapshot(config)
        if not latest:
            print(f"{Colors.RED}❌ No baseline snapshot found. Run 'schemapilot snapshot' first.{Colors.RESET}")
            return 1
        baseline = SchemaSnapshot.load(latest)
        print(f"  Using baseline: {latest}")

    # Get target (current schema or specified snapshot)
    target_path = getattr(args, "target", None)
    if target_path:
        target = SchemaSnapshot.load(target_path)
    else:
        if not extractor.test_connection():
            print(f"{Colors.RED}❌ Cannot connect to database.{Colors.RESET}")
            return 1
        target = extractor.extract()

    # Run drift detection
    detector = DriftDetector(baseline, target)
    report = detector.detect()

    # Output
    fmt = getattr(args, "format", "table")
    if fmt == "json":
        output = format_report_json(report)
    elif fmt == "yaml":
        output = format_report_yaml(report)
    else:
        output = format_report_table(report)

    print(output)

    # Save report if requested
    output_path = getattr(args, "output", None)
    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report.to_json())
        print(f"\n  Report saved to: {output_path}")

    # Save diff to history
    history = _load_history(config)
    history.append({
        "timestamp": datetime.now().isoformat(),
        "type": "diff",
        "description": f"Drift detection: {report.get_summary()['total_changes']} changes, score={report.health_score:.1f}",
    })
    _save_history(config, history)

    return 0 if report.health_score >= 70 else 1


def cmd_generate(args) -> int:
    """Generate migration SQL from drift."""
    config = _load_config(args)
    _ensure_dirs(config)

    extractor = get_extractor(config.database.get_connection_string(), config.database.dialect)

    # Load snapshots
    baseline_path = getattr(args, "baseline", None)
    if baseline_path:
        baseline = SchemaSnapshot.load(baseline_path)
    else:
        latest = _get_latest_snapshot(config)
        if not latest:
            print(f"{Colors.RED}❌ No baseline snapshot found.{Colors.RESET}")
            return 1
        baseline = SchemaSnapshot.load(latest)

    target_path = getattr(args, "target", None)
    if target_path:
        target = SchemaSnapshot.load(target_path)
    else:
        if not extractor.test_connection():
            print(f"{Colors.RED}❌ Cannot connect to database.{Colors.RESET}")
            return 1
        target = extractor.extract()

    # Detect drift
    detector = DriftDetector(baseline, target)
    report = detector.detect()

    if not report.drifts:
        print(f"{Colors.GREEN}✅ No drift detected. No migration needed.{Colors.RESET}")
        return 0

    # Generate migration
    dialect = getattr(args, "dialect", None) or config.database.dialect
    generator = MigrationGenerator(dialect)
    dag = generator.generate(report)

    # Output SQL
    sql = format_migration_sql(dag)
    print(sql)

    # Save SQL file
    output_path = getattr(args, "output", None)
    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(sql)
        print(f"\n  Migration SQL saved to: {output_path}")
    else:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_path = os.path.join(config.migration.directory, f"migration_{timestamp}.sql")
        with open(default_path, "w", encoding="utf-8") as f:
            f.write(sql)
        print(f"\n  Migration SQL saved to: {default_path}")

    return 0


def cmd_migrate(args) -> int:
    """Apply pending migrations."""
    config = _load_config(args)
    dry_run = getattr(args, "dry_run", False)
    sql_file = getattr(args, "sql_file", None)
    confirm = getattr(args, "confirm", False)

    if not sql_file:
        print(f"{Colors.RED}❌ No migration file specified. Use --sql-file or generate one first.{Colors.RESET}")
        return 1

    if not os.path.exists(sql_file):
        print(f"{Colors.RED}❌ Migration file not found: {sql_file}{Colors.RESET}")
        return 1

    with open(sql_file, "r", encoding="utf-8") as f:
        sql_content = f.read()

    if dry_run:
        print(f"{Colors.YELLOW}🏃 Dry Run Mode - SQL will not be executed{Colors.RESET}")
        print(f"\n{sql_content}")
        return 0

    if not confirm:
        print(f"{Colors.YELLOW}⚠️  The following SQL will be executed:{Colors.RESET}")
        print(f"\n{sql_content}\n")
        response = input(f"  {Colors.BOLD}Proceed? [y/N]: {Colors.RESET}")
        if response.lower() not in ("y", "yes"):
            print("  Migration cancelled.")
            return 0

    # Execute migration
    try:
        if config.database.dialect == "sqlite":
            db_path = config.database.database
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            # Execute each statement separately
            statements = [s.strip() for s in sql_content.split(";") if s.strip() and not s.strip().startswith("--")]
            for stmt in statements:
                try:
                    cursor.execute(stmt)
                except sqlite3.OperationalError as e:
                    print(f"  {Colors.YELLOW}⚠️  Statement skipped: {e}{Colors.RESET}")
            conn.commit()
            conn.close()
        else:
            print(f"{Colors.YELLOW}⚠️  Direct migration execution is only supported for SQLite. "
                  f"For {config.database.dialect}, please apply the SQL file manually.{Colors.RESET}")
            return 1

        print(f"{Colors.GREEN}✅ Migration applied successfully!{Colors.RESET}")

        # Record in history
        history = _load_history(config)
        history.append({
            "timestamp": datetime.now().isoformat(),
            "type": "migration",
            "status": "applied",
            "description": f"Applied migration: {sql_file}",
            "sql_file": sql_file,
        })
        _save_history(config, history)

    except Exception as e:
        print(f"{Colors.RED}❌ Migration failed: {e}{Colors.RESET}")
        history = _load_history(config)
        history.append({
            "timestamp": datetime.now().isoformat(),
            "type": "migration",
            "status": "failed",
            "description": f"Failed migration: {sql_file} - {e}",
        })
        _save_history(config, history)
        return 1

    return 0


def cmd_health(args) -> int:
    """Check schema health score."""
    config = _load_config(args)
    _ensure_dirs(config)

    extractor = get_extractor(config.database.get_connection_string(), config.database.dialect)

    # Get baseline
    latest = _get_latest_snapshot(config)
    if not latest:
        print(f"{Colors.YELLOW}⚠️  No baseline snapshot found. Capturing current schema as baseline...{Colors.RESET}")
        if not extractor.test_connection():
            print(f"{Colors.RED}❌ Cannot connect to database.{Colors.RESET}")
            return 1
        snapshot = extractor.extract()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(config.snapshot.directory, f"snapshot_{timestamp}_baseline.json")
        snapshot.save(filepath)
        print(f"{Colors.GREEN}✅ Baseline snapshot saved: {filepath}{Colors.RESET}")
        print(f"  Health Score: {Colors.GREEN}100.0/100{Colors.RESET} (Fresh baseline)")
        return 0

    baseline = SchemaSnapshot.load(latest)

    if not extractor.test_connection():
        print(f"{Colors.RED}❌ Cannot connect to database.{Colors.RESET}")
        return 1

    target = extractor.extract()

    detector = DriftDetector(baseline, target)
    report = detector.detect()

    detailed = getattr(args, "detailed", False)
    output = format_health_report(report, detailed=detailed)
    print(output)

    return 0 if report.health_score >= 70 else 1


def cmd_dashboard(args) -> int:
    """Launch TUI dashboard."""
    config = _load_config(args)
    _ensure_dirs(config)

    extractor = get_extractor(config.database.get_connection_string(), config.database.dialect)

    snapshot = None
    report = None

    # Try to get current schema
    if extractor.test_connection():
        try:
            snapshot = extractor.extract()
        except Exception:
            pass

    # Try to get drift report
    latest = _get_latest_snapshot(config)
    if latest and snapshot:
        try:
            baseline = SchemaSnapshot.load(latest)
            detector = DriftDetector(baseline, snapshot)
            report = detector.detect()
        except Exception:
            pass

    # Load history
    history = _load_history(config)

    output = render_dashboard(snapshot=snapshot, report=report, history=history)
    print(output)

    return 0


def cmd_history(args) -> int:
    """View migration history."""
    config = _load_config(args)
    history = _load_history(config)
    limit = getattr(args, "limit", 20)
    output = format_history_table(history, limit=limit)
    print(output)
    return 0
