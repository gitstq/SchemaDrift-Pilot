"""
SchemaPilot CLI Entry Point
"""

import sys
import argparse
from .commands import (
    cmd_snapshot,
    cmd_diff,
    cmd_migrate,
    cmd_generate,
    cmd_history,
    cmd_dashboard,
    cmd_health,
    cmd_init,
)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="schemapilot",
        description="🔍 SchemaPilot - Lightweight Database Schema Drift Detection & Migration Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  schemapilot init --db sqlite:///myapp.db     Initialize configuration
  schemapilot snapshot                          Capture current schema snapshot
  schemapilot diff                              Detect schema drift
  schemapilot generate                          Generate migration SQL
  schemapilot migrate                           Apply pending migrations
  schemapilot health                            Check schema health score
  schemapilot dashboard                         Launch TUI dashboard
  schemapilot history                           View migration history
        """,
    )

    parser.add_argument("--version", action="version", version="%(prog)s 1.0.0")
    parser.add_argument(
        "--config", "-c",
        default="schemapilot.yaml",
        help="Configuration file path (default: schemapilot.yaml)",
    )
    parser.add_argument(
        "--format", "-f",
        choices=["table", "json", "yaml", "sql"],
        default="table",
        help="Output format (default: table)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # init command
    init_parser = subparsers.add_parser("init", help="Initialize SchemaPilot configuration")
    init_parser.add_argument("--db", required=True, help="Database connection string")
    init_parser.add_argument("--dialect", choices=["sqlite", "mysql", "postgresql"], help="Database dialect (auto-detected if not specified)")
    init_parser.add_argument("--output", "-o", default="schemapilot.yaml", help="Output config file path")

    # snapshot command
    snap_parser = subparsers.add_parser("snapshot", help="Capture current database schema snapshot")
    snap_parser.add_argument("--label", "-l", help="Snapshot label (e.g., 'before-migration')")
    snap_parser.add_argument("--output", "-o", help="Output file path (default: auto-generated)")

    # diff command
    diff_parser = subparsers.add_parser("diff", help="Detect schema drift between snapshots")
    diff_parser.add_argument("--baseline", "-b", help="Baseline snapshot file or tag")
    diff_parser.add_argument("--target", "-t", help="Target snapshot file or tag (default: current schema)")
    diff_parser.add_argument("--output", "-o", help="Output diff report file")

    # generate command
    gen_parser = subparsers.add_parser("generate", help="Generate migration SQL from drift")
    gen_parser.add_argument("--baseline", "-b", help="Baseline snapshot")
    gen_parser.add_argument("--target", "-t", help="Target snapshot")
    gen_parser.add_argument("--output", "-o", help="Output SQL file")
    gen_parser.add_argument("--dialect", choices=["sqlite", "mysql", "postgresql"], help="Target SQL dialect")

    # migrate command
    mig_parser = subparsers.add_parser("migrate", help="Apply pending migrations")
    mig_parser.add_argument("--dry-run", action="store_true", help="Show SQL without executing")
    mig_parser.add_argument("--sql-file", help="Apply specific SQL file")
    mig_parser.add_argument("--confirm", "-y", action="store_true", help="Skip confirmation prompt")

    # health command
    health_parser = subparsers.add_parser("health", help="Check schema health score")
    health_parser.add_argument("--detailed", "-d", action="store_true", help="Show detailed health report")

    # dashboard command
    dash_parser = subparsers.add_parser("dashboard", help="Launch interactive TUI dashboard")

    # history command
    hist_parser = subparsers.add_parser("history", help="View migration history")
    hist_parser.add_argument("--limit", "-n", type=int, default=20, help="Number of records to show")
    hist_parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed history")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    commands_map = {
        "init": cmd_init,
        "snapshot": cmd_snapshot,
        "diff": cmd_diff,
        "generate": cmd_generate,
        "migrate": cmd_migrate,
        "health": cmd_health,
        "dashboard": cmd_dashboard,
        "history": cmd_history,
    }

    try:
        result = commands_map[args.command](args)
        if result and isinstance(result, int):
            sys.exit(result)
    except KeyboardInterrupt:
        print("\n⚠️  Operation cancelled by user.")
        sys.exit(130)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
