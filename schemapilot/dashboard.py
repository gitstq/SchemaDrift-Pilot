"""
SchemaPilot - TUI Dashboard
Interactive terminal UI for schema visualization and drift monitoring.
"""

import os
import sys
import time
from typing import Optional

from .models import DriftReport, SchemaSnapshot
from .formatter import Colors, SEVERITY_ICONS


def _clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')


def _draw_bar(value: float, max_val: float = 100.0, width: int = 30, fill: str = "█", empty: str = "░") -> str:
    """Draw a progress bar."""
    ratio = min(value / max_val, 1.0)
    filled = int(width * ratio)
    return f"{fill * filled}{empty * (width - filled)}"


def _score_color(score: float) -> str:
    if score >= 90:
        return Colors.GREEN
    elif score >= 70:
        return Colors.YELLOW
    else:
        return Colors.RED


def render_dashboard(snapshot: Optional[SchemaSnapshot] = None,
                     report: Optional[DriftReport] = None,
                     history: Optional[list] = None) -> str:
    """Render the full TUI dashboard."""
    lines = []

    # Header
    lines.append(f"{Colors.CYAN}{Colors.BOLD}")
    lines.append("  ╔══════════════════════════════════════════════════════════╗")
    lines.append("  ║          🔍 SchemaPilot Dashboard v1.0.0               ║")
    lines.append("  ║     Database Schema Drift Detection & Migration        ║")
    lines.append("  ╚══════════════════════════════════════════════════════════╝")
    lines.append(f"{Colors.RESET}")

    # Schema Overview
    if snapshot:
        lines.append(f"")
        lines.append(f"  {Colors.BOLD}📊 Schema Overview{Colors.RESET}")
        lines.append(f"  {'─'*54}")
        lines.append(f"  Database: {Colors.CYAN}{snapshot.database}{Colors.RESET}")
        lines.append(f"  Dialect:  {snapshot.dialect.upper()}")
        lines.append(f"  Tables:   {len(snapshot.tables)}")
        lines.append(f"  Snapshot: {snapshot.timestamp[:19]}")
        lines.append(f"  Checksum: {snapshot.compute_checksum()[:16]}...")
        lines.append(f"")

        # Table list
        if snapshot.tables:
            lines.append(f"  {Colors.BOLD}🗂️  Tables{Colors.RESET}")
            lines.append(f"  {'─'*54}")
            lines.append(f"  {'Name':<25} {'Columns':>8} {'Indexes':>8} {'Rows':>8}")
            lines.append(f"  {'─'*25} {'─'*8} {'─'*8} {'─'*8}")
            for table in snapshot.tables:
                rows_str = str(table.row_count) if table.row_count is not None else "-"
                lines.append(f"  {table.name:<25} {len(table.columns):>8} {len(table.indexes):>8} {rows_str:>8}")
            lines.append(f"")

    # Health Score
    if report:
        score = report.health_score
        color = _score_color(score)
        summary = report.get_summary()

        lines.append(f"  {Colors.BOLD}🩺 Health Score{Colors.RESET}")
        lines.append(f"  {'─'*54}")
        lines.append(f"  {color}{_draw_bar(score)}{Colors.RESET} {color}{score:.1f}/100{Colors.RESET}")

        if score >= 90:
            lines.append(f"  Status: {Colors.GREEN}✅ Excellent - Schema is healthy{Colors.RESET}")
        elif score >= 70:
            lines.append(f"  Status: {Colors.YELLOW}⚠️  Fair - Some drifts detected{Colors.RESET}")
        else:
            lines.append(f"  Status: {Colors.RED}❌ Critical - Immediate attention needed{Colors.RESET}")
        lines.append(f"")

        # Drift Summary
        lines.append(f"  {Colors.BOLD}📈 Drift Summary{Colors.RESET}")
        lines.append(f"  {'─'*54}")
        lines.append(f"  🔴 Critical: {summary['critical']:<5} 🟡 Warning: {summary['warning']:<5} 🟢 Info: {summary['info']}")
        lines.append(f"  ➕ Added:    {summary['tables_added'] + summary['columns_added']:<5} ❌ Removed: {summary['tables_removed'] + summary['columns_removed']:<5} ✏️  Modified: {summary['columns_modified']}")
        lines.append(f"")

        # Recent Drifts
        if report.drifts:
            lines.append(f"  {Colors.BOLD}🔍 Recent Drifts (Top 10){Colors.RESET}")
            lines.append(f"  {'─'*54}")
            for drift in report.drifts[:10]:
                sev_icon = SEVERITY_ICONS.get(drift.severity, "•")
                desc = drift.description
                if len(desc) > 50:
                    desc = desc[:47] + "..."
                lines.append(f"  {sev_icon} {desc}")
            if len(report.drifts) > 10:
                lines.append(f"  ... and {len(report.drifts) - 10} more changes")
            lines.append(f"")

    # Migration History
    if history:
        lines.append(f"  {Colors.BOLD}📋 Recent Migrations{Colors.RESET}")
        lines.append(f"  {'─'*54}")
        for record in history[:5]:
            status_icon = "✅" if record.get("status") == "applied" else "⏳"
            lines.append(f"  {status_icon} {record.get('timestamp', 'N/A')[:19]} | {record.get('description', 'N/A')}")
        lines.append(f"")

    # Footer
    lines.append(f"  {'─'*54}")
    lines.append(f"  {Colors.DIM}SchemaPilot v1.0.0 | Zero Dependencies | MIT License{Colors.RESET}")
    lines.append(f"")

    return "\n".join(lines)


def interactive_dashboard(snapshot: Optional[SchemaSnapshot] = None,
                          report: Optional[DriftReport] = None,
                          history: Optional[list] = None):
    """Launch an interactive dashboard loop."""
    try:
        _clear_screen()
        output = render_dashboard(snapshot=snapshot, report=report, history=history)
        print(output)
        print(f"\n  {Colors.DIM}Press Ctrl+C to exit dashboard{Colors.RESET}")
        input()
    except KeyboardInterrupt:
        print(f"\n\n  {Colors.GREEN}Dashboard closed.{Colors.RESET}")
