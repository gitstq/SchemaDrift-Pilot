"""
SchemaPilot - Schema Drift Detector
Compares two schema snapshots and detects differences.
"""

from typing import List, Optional, Tuple

from .models import (
    SchemaSnapshot, Table, Column, Index, ForeignKey,
    DriftItem, DriftReport, MigrationNode, MigrationDAG,
)


class DriftDetector:
    """Detects schema drift between two snapshots."""

    def __init__(self, baseline: SchemaSnapshot, target: SchemaSnapshot):
        self.baseline = baseline
        self.target = target

    def detect(self) -> DriftReport:
        """Run full drift detection and return a report."""
        drifts = []

        baseline_tables = {t.name.lower(): t for t in self.baseline.tables}
        target_tables = {t.name.lower(): t for t in self.target.tables}

        # Detect added tables
        for name in set(target_tables.keys()) - set(baseline_tables.keys()):
            table = target_tables[name]
            drifts.append(DriftItem(
                change_type="table_added",
                severity="info",
                table_name=table.name,
                object_type="table",
                object_name=table.name,
                description=f"Table '{table.name}' was added ({len(table.columns)} columns)",
                new_value=f"{len(table.columns)} columns",
            ))

        # Detect removed tables
        for name in set(baseline_tables.keys()) - set(target_tables.keys()):
            table = baseline_tables[name]
            drifts.append(DriftItem(
                change_type="table_removed",
                severity="critical",
                table_name=table.name,
                object_type="table",
                object_name=table.name,
                description=f"Table '{table.name}' was REMOVED ({len(table.columns)} columns lost)",
                old_value=f"{len(table.columns)} columns",
            ))

        # Detect changes in common tables
        for name in set(baseline_tables.keys()) & set(target_tables.keys()):
            b_table = baseline_tables[name]
            t_table = target_tables[name]
            drifts.extend(self._diff_table(b_table, t_table))

        report = DriftReport(
            baseline_checksum=self.baseline.compute_checksum(),
            target_checksum=self.target.compute_checksum(),
            baseline_timestamp=self.baseline.timestamp,
            target_timestamp=self.target.timestamp,
            drifts=drifts,
        )
        report.health_score = report.compute_health_score()
        report.summary = report.get_summary()
        return report

    def _diff_table(self, baseline: Table, target: Table) -> List[DriftItem]:
        """Detect differences between two tables."""
        drifts = []

        b_cols = {c.name.lower(): c for c in baseline.columns}
        t_cols = {c.name.lower(): c for c in target.columns}

        # Added columns
        for name in set(t_cols.keys()) - set(b_cols.keys()):
            col = t_cols[name]
            drifts.append(DriftItem(
                change_type="column_added",
                severity="info",
                table_name=baseline.name,
                object_type="column",
                object_name=col.name,
                description=f"Column '{col.name}' ({col.data_type}) added to table '{baseline.name}'",
                new_value=f"{col.data_type}, nullable={col.nullable}",
            ))

        # Removed columns
        for name in set(b_cols.keys()) - set(t_cols.keys()):
            col = b_cols[name]
            severity = "critical" if col.is_primary_key else "warning"
            drifts.append(DriftItem(
                change_type="column_removed",
                severity=severity,
                table_name=baseline.name,
                object_type="column",
                object_name=col.name,
                description=f"Column '{col.name}' ({col.data_type}) REMOVED from table '{baseline.name}'",
                old_value=f"{col.data_type}, nullable={col.nullable}",
            ))

        # Modified columns
        for name in set(b_cols.keys()) & set(t_cols.keys()):
            b_col = b_cols[name]
            t_col = t_cols[name]
            drifts.extend(self._diff_column(baseline.name, b_col, t_col))

        # Index changes
        drifts.extend(self._diff_indexes(baseline, target))

        # Foreign key changes
        drifts.extend(self._diff_foreign_keys(baseline, target))

        return drifts

    def _diff_column(self, table_name: str, baseline: Column, target: Column) -> List[DriftItem]:
        """Detect differences between two columns."""
        drifts = []
        changes = []

        if baseline.data_type.lower() != target.data_type.lower():
            changes.append(f"type: {baseline.data_type} → {target.data_type}")
        if baseline.nullable != target.nullable:
            changes.append(f"nullable: {baseline.nullable} → {target.nullable}")
        if baseline.default_value != target.default_value:
            changes.append(f"default: {baseline.default_value} → {target.default_value}")
        if baseline.is_primary_key != target.is_primary_key:
            changes.append(f"primary_key: {baseline.is_primary_key} → {target.is_primary_key}")
        if baseline.is_unique != target.is_unique:
            changes.append(f"unique: {baseline.is_unique} → {target.is_unique}")
        if baseline.max_length != target.max_length:
            changes.append(f"max_length: {baseline.max_length} → {target.max_length}")

        if changes:
            severity = "critical" if any("primary_key" in c for c in changes) else "warning"
            drifts.append(DriftItem(
                change_type="column_modified",
                severity=severity,
                table_name=table_name,
                object_type="column",
                object_name=baseline.name,
                description=f"Column '{baseline.name}' modified in '{table_name}': {'; '.join(changes)}",
                old_value=f"{baseline.data_type}, nullable={baseline.nullable}, default={baseline.default_value}",
                new_value=f"{target.data_type}, nullable={target.nullable}, default={target.default_value}",
            ))

        return drifts

    def _diff_indexes(self, baseline: Table, target: Table) -> List[DriftItem]:
        """Detect index changes."""
        drifts = []
        b_idxs = {i.name.lower(): i for i in baseline.indexes}
        t_idxs = {i.name.lower(): i for i in target.indexes}

        for name in set(t_idxs.keys()) - set(b_idxs.keys()):
            idx = t_idxs[name]
            drifts.append(DriftItem(
                change_type="index_added",
                severity="info",
                table_name=baseline.name,
                object_type="index",
                object_name=idx.name,
                description=f"Index '{idx.name}' ({', '.join(idx.columns)}) added to '{baseline.name}'",
            ))

        for name in set(b_idxs.keys()) - set(t_idxs.keys()):
            idx = b_idxs[name]
            drifts.append(DriftItem(
                change_type="index_removed",
                severity="warning",
                table_name=baseline.name,
                object_type="index",
                object_name=idx.name,
                description=f"Index '{idx.name}' ({', '.join(idx.columns)}) REMOVED from '{baseline.name}'",
            ))

        return drifts

    def _diff_foreign_keys(self, baseline: Table, target: Table) -> List[DriftItem]:
        """Detect foreign key changes."""
        drifts = []
        b_fks = {fk.name.lower(): fk for fk in baseline.foreign_keys}
        t_fks = {fk.name.lower(): fk for fk in target.foreign_keys}

        for name in set(t_fks.keys()) - set(b_fks.keys()):
            fk = t_fks[name]
            drifts.append(DriftItem(
                change_type="fk_added",
                severity="info",
                table_name=baseline.name,
                object_type="foreign_key",
                object_name=fk.name,
                description=f"Foreign key '{fk.name}' added: {baseline.name}({', '.join(fk.columns)}) → {fk.ref_table}({', '.join(fk.ref_columns)})",
            ))

        for name in set(b_fks.keys()) - set(t_fks.keys()):
            fk = b_fks[name]
            drifts.append(DriftItem(
                change_type="fk_removed",
                severity="critical",
                table_name=baseline.name,
                object_type="foreign_key",
                object_name=fk.name,
                description=f"Foreign key '{fk.name}' REMOVED: {baseline.name}({', '.join(fk.columns)}) → {fk.ref_table}({', '.join(fk.ref_columns)})",
            ))

        return drifts


class MigrationGenerator:
    """Generates migration SQL from drift report."""

    def __init__(self, dialect: str = "sqlite"):
        self.dialect = dialect

    def generate(self, report: DriftReport) -> MigrationDAG:
        """Generate migration DAG from drift report."""
        nodes = []
        node_id = 0

        # Process removals first (reverse dependency order)
        for drift in report.drifts:
            if drift.change_type == "table_removed":
                node_id += 1
                sql = self._drop_table_sql(drift.table_name)
                nodes.append(MigrationNode(
                    migration_id=f"mig_{node_id:03d}",
                    description=f"Drop table '{drift.table_name}'",
                    sql=sql,
                    table_name=drift.table_name,
                    change_type="table_removed",
                ))

        # Remove foreign keys before removing columns
        for drift in report.drifts:
            if drift.change_type == "fk_removed":
                node_id += 1
                sql = self._drop_fk_sql(drift.table_name, drift.object_name)
                nodes.append(MigrationNode(
                    migration_id=f"mig_{node_id:03d}",
                    description=f"Drop foreign key '{drift.object_name}' from '{drift.table_name}'",
                    sql=sql,
                    table_name=drift.table_name,
                    change_type="fk_removed",
                ))

        # Remove indexes
        for drift in report.drifts:
            if drift.change_type == "index_removed":
                node_id += 1
                sql = self._drop_index_sql(drift.object_name)
                nodes.append(MigrationNode(
                    migration_id=f"mig_{node_id:03d}",
                    description=f"Drop index '{drift.object_name}'",
                    sql=sql,
                    table_name=drift.table_name,
                    change_type="index_removed",
                ))

        # Remove columns
        for drift in report.drifts:
            if drift.change_type == "column_removed":
                node_id += 1
                sql = self._drop_column_sql(drift.table_name, drift.object_name)
                deps = [n.migration_id for n in nodes if n.table_name == drift.table_name and n.change_type == "fk_removed"]
                nodes.append(MigrationNode(
                    migration_id=f"mig_{node_id:03d}",
                    description=f"Drop column '{drift.object_name}' from '{drift.table_name}'",
                    sql=sql,
                    table_name=drift.table_name,
                    change_type="column_removed",
                    dependencies=deps,
                ))

        # Modify columns
        for drift in report.drifts:
            if drift.change_type == "column_modified":
                node_id += 1
                sql = self._modify_column_sql(drift.table_name, drift.object_name, drift.new_value)
                nodes.append(MigrationNode(
                    migration_id=f"mig_{node_id:03d}",
                    description=f"Modify column '{drift.object_name}' in '{drift.table_name}'",
                    sql=sql,
                    table_name=drift.table_name,
                    change_type="column_modified",
                ))

        # Add columns
        for drift in report.drifts:
            if drift.change_type == "column_added":
                node_id += 1
                sql = self._add_column_sql(drift.table_name, drift.object_name, drift.new_value)
                nodes.append(MigrationNode(
                    migration_id=f"mig_{node_id:03d}",
                    description=f"Add column '{drift.object_name}' to '{drift.table_name}'",
                    sql=sql,
                    table_name=drift.table_name,
                    change_type="column_added",
                ))

        # Add indexes
        for drift in report.drifts:
            if drift.change_type == "index_added":
                node_id += 1
                sql = self._add_index_sql(drift.table_name, drift.object_name)
                nodes.append(MigrationNode(
                    migration_id=f"mig_{node_id:03d}",
                    description=f"Add index '{drift.object_name}' on '{drift.table_name}'",
                    sql=sql,
                    table_name=drift.table_name,
                    change_type="index_added",
                ))

        # Add foreign keys
        for drift in report.drifts:
            if drift.change_type == "fk_added":
                node_id += 1
                sql = self._add_fk_sql(drift.table_name, drift.object_name)
                nodes.append(MigrationNode(
                    migration_id=f"mig_{node_id:03d}",
                    description=f"Add foreign key '{drift.object_name}' on '{drift.table_name}'",
                    sql=sql,
                    table_name=drift.table_name,
                    change_type="fk_added",
                ))

        # Add tables (after all modifications)
        for drift in report.drifts:
            if drift.change_type == "table_added":
                node_id += 1
                sql = self._create_table_sql(drift.table_name, drift.new_value)
                nodes.append(MigrationNode(
                    migration_id=f"mig_{node_id:03d}",
                    description=f"Create table '{drift.table_name}'",
                    sql=sql,
                    table_name=drift.table_name,
                    change_type="table_added",
                ))

        return MigrationDAG(nodes=nodes)

    def _drop_table_sql(self, table_name: str) -> str:
        return f"DROP TABLE IF EXISTS \"{table_name}\";"

    def _create_table_sql(self, table_name: str, info: str) -> str:
        return f"-- Create table '{table_name}' ({info})\n-- Please review and complete the column definitions\nCREATE TABLE \"{table_name}\" (\n  -- Define columns here\n  id INTEGER PRIMARY KEY\n);"

    def _drop_column_sql(self, table_name: str, col_name: str) -> str:
        if self.dialect == "sqlite":
            return f"-- SQLite does not support DROP COLUMN directly.\n-- Consider recreating table '{table_name}' without column '{col_name}'."
        return f"ALTER TABLE \"{table_name}\" DROP COLUMN \"{col_name}\";"

    def _add_column_sql(self, table_name: str, col_name: str, info: str) -> str:
        parts = info.split(", ") if info else ["TEXT"]
        dtype = parts[0] if parts else "TEXT"
        nullable = True
        for p in parts[1:]:
            if "nullable=" in p:
                nullable = p.split("=")[1].lower() == "true"
        null_str = "" if nullable else " NOT NULL"
        return f"ALTER TABLE \"{table_name}\" ADD COLUMN \"{col_name}\" {dtype}{null_str};"

    def _modify_column_sql(self, table_name: str, col_name: str, info: str) -> str:
        if self.dialect == "sqlite":
            return f"-- SQLite does not support ALTER COLUMN directly.\n-- Consider recreating table '{table_name}' with modified column '{col_name}'."
        parts = info.split(", ") if info else []
        dtype = parts[0] if parts else "TEXT"
        return f"ALTER TABLE \"{table_name}\" ALTER COLUMN \"{col_name}\" TYPE {dtype};"

    def _drop_index_sql(self, idx_name: str) -> str:
        if self.dialect == "mysql":
            return f"DROP INDEX \"{idx_name}\";"
        return f"DROP INDEX IF EXISTS \"{idx_name}\";"

    def _add_index_sql(self, table_name: str, idx_name: str) -> str:
        return f"-- Add index '{idx_name}' on table '{table_name}'\n-- Please review and complete column list\nCREATE INDEX \"{idx_name}\" ON \"{table_name}\" (/* columns */);"

    def _drop_fk_sql(self, table_name: str, fk_name: str) -> str:
        if self.dialect == "sqlite":
            return f"-- SQLite does not support DROP CONSTRAINT directly.\n-- Foreign key '{fk_name}' will be removed on table recreation."
        return f"ALTER TABLE \"{table_name}\" DROP CONSTRAINT \"{fk_name}\";"

    def _add_fk_sql(self, table_name: str, fk_name: str) -> str:
        return f"-- Add foreign key '{fk_name}' on table '{table_name}'\n-- Please review and complete the constraint definition\nALTER TABLE \"{table_name}\" ADD CONSTRAINT \"{fk_name}\" FOREIGN KEY (/* columns */) REFERENCES /* ref_table */ (/* ref_columns */);"
