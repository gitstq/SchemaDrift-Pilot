"""
SchemaPilot - Database Schema Models
Defines the data structures for schema representation.
"""

import hashlib
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class Column:
    """Represents a database table column."""
    name: str
    data_type: str
    nullable: bool = True
    default_value: Optional[str] = None
    is_primary_key: bool = False
    is_unique: bool = False
    is_auto_increment: bool = False
    max_length: Optional[int] = None
    comment: Optional[str] = None
    ordinal_position: int = 0

    def fingerprint(self) -> str:
        """Generate a unique fingerprint for this column definition."""
        parts = [
            self.name.lower(),
            self.data_type.lower(),
            str(self.nullable),
            str(self.default_value),
            str(self.is_primary_key),
            str(self.is_unique),
            str(self.is_auto_increment),
            str(self.max_length),
        ]
        raw = "|".join(parts)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Column":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class Index:
    """Represents a database index."""
    name: str
    columns: List[str] = field(default_factory=list)
    is_unique: bool = False
    index_type: str = "BTREE"

    def fingerprint(self) -> str:
        raw = f"{self.name.lower()}|{','.join(sorted(c.lower() for c in self.columns))}|{self.is_unique}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Index":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class ForeignKey:
    """Represents a foreign key constraint."""
    name: str
    columns: List[str] = field(default_factory=list)
    ref_table: str = ""
    ref_columns: List[str] = field(default_factory=list)
    on_delete: str = "RESTRICT"
    on_update: str = "RESTRICT"

    def fingerprint(self) -> str:
        raw = f"{self.name.lower()}|{','.join(self.columns)}|{self.ref_table.lower()}|{','.join(self.ref_columns)}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ForeignKey":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class Table:
    """Represents a database table."""
    name: str
    columns: List[Column] = field(default_factory=list)
    indexes: List[Index] = field(default_factory=list)
    foreign_keys: List[ForeignKey] = field(default_factory=list)
    comment: Optional[str] = None
    row_count: Optional[int] = None

    def fingerprint(self) -> str:
        """Generate a fingerprint for the entire table schema."""
        col_fps = sorted(c.fingerprint() for c in self.columns)
        idx_fps = sorted(i.fingerprint() for i in self.indexes)
        fk_fps = sorted(f.fingerprint() for f in self.foreign_keys)
        raw = f"{self.name.lower()}|{'|'.join(col_fps)}|{'|'.join(idx_fps)}|{'|'.join(fk_fps)}"
        return hashlib.sha256(raw.encode()).hexdigest()[:24]

    def get_column(self, name: str) -> Optional[Column]:
        for col in self.columns:
            if col.name.lower() == name.lower():
                return col
        return None

    def get_primary_key_columns(self) -> List[Column]:
        return [c for c in self.columns if c.is_primary_key]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "columns": [c.to_dict() for c in self.columns],
            "indexes": [i.to_dict() for i in self.indexes],
            "foreign_keys": [fk.to_dict() for fk in self.foreign_keys],
            "comment": self.comment,
            "row_count": self.row_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Table":
        columns = [Column.from_dict(c) for c in data.get("columns", [])]
        indexes = [Index.from_dict(i) for i in data.get("indexes", [])]
        foreign_keys = [ForeignKey.from_dict(fk) for fk in data.get("foreign_keys", [])]
        return cls(
            name=data["name"],
            columns=columns,
            indexes=indexes,
            foreign_keys=foreign_keys,
            comment=data.get("comment"),
            row_count=data.get("row_count"),
        )


@dataclass
class SchemaSnapshot:
    """Represents a complete database schema snapshot."""
    database: str
    dialect: str
    tables: List[Table] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    label: Optional[str] = None
    version: str = "1.0.0"
    checksum: Optional[str] = None

    def compute_checksum(self) -> str:
        """Compute a checksum for the entire schema."""
        table_fps = sorted(t.fingerprint() for t in self.tables)
        raw = f"{self.database}|{self.dialect}|{'|'.join(table_fps)}"
        return hashlib.sha256(raw.encode()).hexdigest()[:32]

    def get_table(self, name: str) -> Optional[Table]:
        for t in self.tables:
            if t.name.lower() == name.lower():
                return t
        return None

    def table_names(self) -> List[str]:
        return sorted(t.name for t in self.tables)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "database": self.database,
            "dialect": self.dialect,
            "tables": [t.to_dict() for t in self.tables],
            "timestamp": self.timestamp,
            "label": self.label,
            "version": self.version,
            "checksum": self.compute_checksum(),
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SchemaSnapshot":
        tables = [Table.from_dict(t) for t in data.get("tables", [])]
        return cls(
            database=data["database"],
            dialect=data["dialect"],
            tables=tables,
            timestamp=data.get("timestamp", datetime.now().isoformat()),
            label=data.get("label"),
            version=data.get("version", "1.0.0"),
            checksum=data.get("checksum"),
        )

    @classmethod
    def from_json(cls, json_str: str) -> "SchemaSnapshot":
        return cls.from_dict(json.loads(json_str))

    def save(self, filepath: str) -> None:
        """Save snapshot to JSON file."""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(self.to_json())

    @classmethod
    def load(cls, filepath: str) -> "SchemaSnapshot":
        """Load snapshot from JSON file."""
        with open(filepath, "r", encoding="utf-8") as f:
            return cls.from_json(f.read())


@dataclass
class DriftItem:
    """Represents a single schema drift/change."""
    change_type: str  # 'table_added', 'table_removed', 'column_added', 'column_removed', 'column_modified', 'index_added', 'index_removed', 'fk_added', 'fk_removed'
    severity: str  # 'critical', 'warning', 'info'
    table_name: str
    object_type: str  # 'table', 'column', 'index', 'foreign_key'
    object_name: str
    description: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    migration_sql: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DriftReport:
    """Complete drift detection report."""
    baseline_checksum: str
    target_checksum: str
    baseline_timestamp: str
    target_timestamp: str
    drifts: List[DriftItem] = field(default_factory=list)
    health_score: float = 100.0
    summary: Dict[str, int] = field(default_factory=dict)

    def compute_health_score(self) -> float:
        """Compute schema health score based on drifts."""
        score = 100.0
        for drift in self.drifts:
            if drift.severity == "critical":
                score -= 15.0
            elif drift.severity == "warning":
                score -= 5.0
            elif drift.severity == "info":
                score -= 1.0
        return max(0.0, score)

    def get_summary(self) -> Dict[str, int]:
        """Get summary statistics."""
        summary = {
            "total_changes": len(self.drifts),
            "critical": sum(1 for d in self.drifts if d.severity == "critical"),
            "warning": sum(1 for d in self.drifts if d.severity == "warning"),
            "info": sum(1 for d in self.drifts if d.severity == "info"),
            "tables_added": sum(1 for d in self.drifts if d.change_type == "table_added"),
            "tables_removed": sum(1 for d in self.drifts if d.change_type == "table_removed"),
            "columns_added": sum(1 for d in self.drifts if d.change_type == "column_added"),
            "columns_removed": sum(1 for d in self.drifts if d.change_type == "column_removed"),
            "columns_modified": sum(1 for d in self.drifts if d.change_type == "column_modified"),
        }
        return summary

    def to_dict(self) -> Dict[str, Any]:
        self.health_score = self.compute_health_score()
        self.summary = self.get_summary()
        return {
            "baseline_checksum": self.baseline_checksum,
            "target_checksum": self.target_checksum,
            "baseline_timestamp": self.baseline_timestamp,
            "target_timestamp": self.target_timestamp,
            "health_score": self.health_score,
            "summary": self.summary,
            "drifts": [d.to_dict() for d in self.drifts],
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)


@dataclass
class MigrationNode:
    """Represents a node in the migration DAG."""
    migration_id: str
    description: str
    sql: str
    dependencies: List[str] = field(default_factory=list)
    table_name: Optional[str] = None
    change_type: str = ""
    status: str = "pending"  # pending, applied, failed, skipped

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class MigrationDAG:
    """Directed Acyclic Graph for migration ordering."""
    nodes: List[MigrationNode] = field(default_factory=list)

    def topological_sort(self) -> List[MigrationNode]:
        """Return migrations in dependency order."""
        node_map = {n.migration_id: n for n in self.nodes}
        in_degree = {nid: 0 for nid in node_map}
        adj = {nid: [] for nid in node_map}

        for node in self.nodes:
            for dep in node.dependencies:
                if dep in node_map:
                    adj[dep].append(node.migration_id)
                    in_degree[node.migration_id] += 1

        queue = [nid for nid, deg in in_degree.items() if deg == 0]
        result = []

        while queue:
            nid = queue.pop(0)
            result.append(node_map[nid])
            for neighbor in adj[nid]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(result) != len(self.nodes):
            raise ValueError("Circular dependency detected in migration DAG")

        return result

    def to_dict(self) -> Dict[str, Any]:
        return {"nodes": [n.to_dict() for n in self.nodes]}
