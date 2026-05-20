"""
SchemaPilot - Report Formatter
Formats drift reports for various output formats.
"""

import json
from typing import List, Optional
from .models import DriftReport, DriftItem, MigrationDAG


# ANSI color codes
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"


SEVERITY_COLORS = {
    "critical": Colors.RED,
    "warning": Colors.YELLOW,
    "info": Colors.GREEN,
}

SEVERITY_ICONS = {
    "critical": "🔴",
    "warning": "🟡",
    "info": "🟢",
}

CHANGE_ICONS = {
    "table_added": "➕",
    "table_removed": "❌",
    "column_added": "➕",
    "column_removed": "❌",
    "column_modified": "✏️",
    "index_added": "🔍",
    "index_removed": "🔍",
    "fk_added": "🔗",
    "fk_removed": "🔗",
}


def format_report_table(report: DriftReport) -> str:
    """Format drift report as a colored table."""
    lines = []
    lines.append(f"\n{Colors.BOLD}{'='*60}{Colors.RESET}")
    lines.append(f"{Colors.BOLD}🔍 SchemaPilot - Schema Drift Report{Colors.RESET}")
    lines.append(f"{Colors.BOLD}{'='*60}{Colors.RESET}")
    lines.append(f"")
    lines.append(f"  Baseline: {report.baseline_checksum} ({report.baseline_timestamp})")
    lines.append(f"  Target:   {report.target_checksum} ({report.target_timestamp})")
    lines.append(f"")

    # Health score
    score = report.health_score
    if score >= 90:
        score_color = Colors.GREEN
    elif score >= 70:
        score_color = Colors.YELLOW
    else:
        score_color = Colors.RED

    lines.append(f"  {Colors.BOLD}Health Score: {score_color}{score:.1f}/100{Colors.RESET}")
    lines.append(f"")

    # Summary
    summary = report.get_summary()
    lines.append(f"  {Colors.BOLD}Summary:{Colors.RESET}")
    lines.append(f"    Total Changes: {summary['total_changes']}")
    lines.append(f"    {Colors.RED}Critical: {summary['critical']}{Colors.RESET}  "
                 f"{Colors.YELLOW}Warning: {summary['warning']}{Colors.RESET}  "
                 f"{Colors.GREEN}Info: {summary['info']}{Colors.RESET}")
    lines.append(f"")

    if not report.drifts:
        lines.append(f"  {Colors.GREEN}✅ No schema drift detected!{Colors.RESET}")
        lines.append(f"")
        lines.append(f"{Colors.BOLD}{'='*60}{Colors.RESET}")
        return "\n".join(lines)

    # Drift details
    lines.append(f"  {Colors.BOLD}Drift Details:{Colors.RESET}")
    lines.append(f"  {'─'*56}")

    for i, drift in enumerate(report.drifts, 1):
        icon = CHANGE_ICONS.get(drift.change_type, "•")
        sev_color = SEVERITY_COLORS.get(drift.severity, "")
        sev_icon = SEVERITY_ICONS.get(drift.severity, "")

        lines.append(f"  {icon} {sev_color}{drift.description}{Colors.RESET}")

        if drift.old_value:
            lines.append(f"    {Colors.DIM}Old: {drift.old_value}{Colors.RESET}")
        if drift.new_value:
            lines.append(f"    {Colors.DIM}New: {drift.new_value}{Colors.RESET}")
        lines.append(f"")

    lines.append(f"{Colors.BOLD}{'='*60}{Colors.RESET}")
    return "\n".join(lines)


def format_report_json(report: DriftReport) -> str:
    """Format drift report as JSON."""
    return report.to_json()


def format_report_yaml(report: DriftReport) -> str:
    """Format drift report as YAML."""
    import yaml
    return yaml.dump(report.to_dict(), default_flow_style=False, allow_unicode=True)


def format_migration_sql(dag: MigrationDAG) -> str:
    """Format migration DAG as SQL script."""
    lines = []
    lines.append("-- ============================================================")
    lines.append("-- SchemaPilot - Generated Migration Script")
    lines.append("-- ============================================================")
    lines.append("")

    try:
        ordered = dag.topological_sort()
    except ValueError as e:
        lines.append(f"-- ⚠️  WARNING: {e}")
        ordered = dag.nodes

    for node in ordered:
        lines.append(f"-- [{node.migration_id}] {node.description}")
        if node.dependencies:
            lines.append(f"-- Dependencies: {', '.join(node.dependencies)}")
        lines.append(f"{node.sql}")
        lines.append("")

    lines.append("-- ============================================================")
    lines.append("-- End of migration script")
    lines.append("-- ============================================================")
    return "\n".join(lines)


def format_health_report(report: DriftReport, detailed: bool = False) -> str:
    """Format a health score report."""
    lines = []
    score = report.health_score

    if score >= 90:
        grade = "A"
        color = Colors.GREEN
        status = "Excellent"
    elif score >= 80:
        grade = "B"
        color = Colors.GREEN
        status = "Good"
    elif score >= 70:
        grade = "C"
        color = Colors.YELLOW
        status = "Fair"
    elif score >= 60:
        grade = "D"
        color = Colors.YELLOW
        status = "Poor"
    else:
        grade = "F"
        color = Colors.RED
        status = "Critical"

    lines.append(f"\n{Colors.BOLD}{'='*50}{Colors.RESET}")
    lines.append(f"{Colors.BOLD}🩺 Schema Health Report{Colors.RESET}")
    lines.append(f"{Colors.BOLD}{'='*50}{Colors.RESET}")
    lines.append(f"")
    lines.append(f"  Overall Score: {color}{Colors.BOLD}{score:.1f}/100{Colors.RESET}")
    lines.append(f"  Grade: {color}{Colors.BOLD}{grade}{Colors.RESET} ({status})")
    lines.append(f"")

    summary = report.get_summary()
    lines.append(f"  Issues Found:")
    lines.append(f"    🔴 Critical: {summary['critical']}")
    lines.append(f"    🟡 Warning:  {summary['warning']}")
    lines.append(f"    🟢 Info:     {summary['info']}")
    lines.append(f"")

    if detailed and report.drifts:
        lines.append(f"  {Colors.BOLD}Detailed Issues:{Colors.RESET}")
        for drift in report.drifts:
            sev_icon = SEVERITY_ICONS.get(drift.severity, "•")
            lines.append(f"    {sev_icon} [{drift.severity.upper()}] {drift.description}")
        lines.append(f"")

    # Recommendations
    lines.append(f"  {Colors.BOLD}Recommendations:{Colors.RESET}")
    if summary["critical"] > 0:
        lines.append(f"    ⚠️  Address {summary['critical']} critical issue(s) immediately")
    if summary["warning"] > 0:
        lines.append(f"    💡 Review {summary['warning']} warning(s) before next release")
    if summary["tables_removed"] > 0:
        lines.append(f"    🗑️  Verify table removals are intentional")
    if summary["columns_removed"] > 0:
        lines.append(f"    🔍 Check for code references to removed columns")
    if not report.drifts:
        lines.append(f"    ✅ Schema is healthy! No issues detected.")

    lines.append(f"")
    lines.append(f"{Colors.BOLD}{'='*50}{Colors.RESET}")
    return "\n".join(lines)


def format_history_table(history: List[dict], limit: int = 20) -> str:
    """Format migration history as a table."""
    lines = []
    lines.append(f"\n{Colors.BOLD}{'='*60}{Colors.RESET}")
    lines.append(f"{Colors.BOLD}📋 Migration History{Colors.RESET}")
    lines.append(f"{Colors.BOLD}{'='*60}{Colors.RESET}")
    lines.append(f"")

    if not history:
        lines.append(f"  {Colors.DIM}No migration history found.{Colors.RESET}")
    else:
        for record in history[:limit]:
            status_icon = "✅" if record.get("status") == "applied" else "⏳" if record.get("status") == "pending" else "❌"
            lines.append(f"  {status_icon} {record.get('timestamp', 'N/A')} | {record.get('description', 'N/A')}")
            if record.get("sql"):
                lines.append(f"    {Colors.DIM}{record['sql'][:80]}{'...' if len(record['sql']) > 80 else ''}{Colors.RESET}")

    lines.append(f"")
    lines.append(f"{Colors.BOLD}{'='*60}{Colors.RESET}")
    return "\n".join(lines)
