"""
SchemaPilot - Configuration Management
"""

import os
import yaml
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, Any


@dataclass
class DatabaseConfig:
    """Database connection configuration."""
    dialect: str = "sqlite"
    host: str = "localhost"
    port: int = 0
    database: str = ""
    username: str = ""
    password: str = ""
    connection_string: str = ""

    def get_connection_string(self) -> str:
        if self.connection_string:
            return self.connection_string
        if self.dialect == "sqlite":
            return f"sqlite:///{self.database}"
        elif self.dialect == "mysql":
            port = self.port or 3306
            return f"mysql://{self.username}:{self.password}@{self.host}:{port}/{self.database}"
        elif self.dialect == "postgresql":
            port = self.port or 5432
            return f"postgresql://{self.username}:{self.password}@{self.host}:{port}/{self.database}"
        return self.connection_string


@dataclass
class SnapshotConfig:
    """Snapshot storage configuration."""
    directory: str = ".schemapilot/snapshots"
    auto_label: bool = True
    max_snapshots: int = 50


@dataclass
class MigrationConfig:
    """Migration configuration."""
    directory: str = ".schemapilot/migrations"
    naming_pattern: str = "{timestamp}_{label}"
    auto_backup: bool = True
    confirm_before_apply: bool = True


@dataclass
class SchemaPilotConfig:
    """Main configuration container."""
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    snapshot: SnapshotConfig = field(default_factory=SnapshotConfig)
    migration: MigrationConfig = field(default_factory=MigrationConfig)
    version: str = "1.0.0"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "database": asdict(self.database),
            "snapshot": asdict(self.snapshot),
            "migration": asdict(self.migration),
        }

    def save(self, filepath: str) -> None:
        """Save configuration to YAML file."""
        os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            yaml.dump(self.to_dict(), f, default_flow_style=False, allow_unicode=True)

    @classmethod
    def load(cls, filepath: str) -> "SchemaPilotConfig":
        """Load configuration from YAML file."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Configuration file not found: {filepath}")
        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SchemaPilotConfig":
        db_data = data.get("database", {})
        snap_data = data.get("snapshot", {})
        mig_data = data.get("migration", {})
        return cls(
            database=DatabaseConfig(**{k: v for k, v in db_data.items() if k in DatabaseConfig.__dataclass_fields__}),
            snapshot=SnapshotConfig(**{k: v for k, v in snap_data.items() if k in SnapshotConfig.__dataclass_fields__}),
            migration=MigrationConfig(**{k: v for k, v in mig_data.items() if k in MigrationConfig.__dataclass_fields__}),
            version=data.get("version", "1.0.0"),
        )

    @classmethod
    def from_db_string(cls, connection_string: str, dialect: Optional[str] = None) -> "SchemaPilotConfig":
        """Create config from a database connection string."""
        if dialect is None:
            if connection_string.startswith("sqlite"):
                dialect = "sqlite"
            elif connection_string.startswith("mysql"):
                dialect = "mysql"
            elif connection_string.startswith("postgresql") or connection_string.startswith("postgres"):
                dialect = "postgresql"
            else:
                dialect = "unknown"

        db_config = DatabaseConfig(dialect=dialect, connection_string=connection_string)
        if dialect == "sqlite":
            # Extract database path from sqlite:///path
            parts = connection_string.replace("sqlite:///", "")
            db_config.database = parts
        elif "://" in connection_string:
            # Parse standard connection string
            try:
                proto_rest = connection_string.split("://", 1)
                if "@" in proto_rest[1]:
                    user_pass, host_db = proto_rest[1].rsplit("@", 1)
                    if ":" in user_pass:
                        db_config.username, db_config.password = user_pass.split(":", 1)
                    else:
                        db_config.username = user_pass
                    if "/" in host_db:
                        host_port, db_name = host_db.split("/", 1)
                        if ":" in host_port:
                            db_config.host, port_str = host_port.split(":", 1)
                            db_config.port = int(port_str)
                        else:
                            db_config.host = host_port
                        db_config.database = db_name
            except (ValueError, IndexError):
                pass

        return cls(database=db_config)
