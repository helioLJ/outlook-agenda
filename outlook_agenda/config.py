"""Configuration storage helpers for the CLI."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


class ConfigError(RuntimeError):
    """Raised when local configuration is missing or invalid."""


@dataclass(frozen=True, slots=True)
class AppPaths:
    """Paths used to persist local, user-specific state."""

    config_dir: Path
    config_file: Path
    token_cache_file: Path


def get_app_paths(config_dir: Path | None = None) -> AppPaths:
    """Build the default path set for configuration and token cache files."""
    base_dir = config_dir or (Path.home() / ".config" / "outlook-agenda")
    return AppPaths(
        config_dir=base_dir,
        config_file=base_dir / "config.json",
        token_cache_file=base_dir / "token_cache.bin",
    )


def save_client_id(client_id: str, paths: AppPaths | None = None) -> Path:
    """Persist the Microsoft Entra application client ID to disk."""
    normalized_client_id = client_id.strip()
    if not normalized_client_id:
        raise ConfigError("Client ID cannot be empty.")

    active_paths = paths or get_app_paths()
    active_paths.config_dir.mkdir(parents=True, exist_ok=True)
    active_paths.config_file.write_text(
        json.dumps({"client_id": normalized_client_id}, indent=2),
        encoding="utf-8",
    )
    return active_paths.config_file


def load_client_id(paths: AppPaths | None = None) -> str:
    """Load the configured client ID from disk."""
    active_paths = paths or get_app_paths()
    if not active_paths.config_file.exists():
        raise ConfigError("missing_client_id")

    payload = json.loads(active_paths.config_file.read_text(encoding="utf-8"))
    client_id = str(payload.get("client_id", "")).strip()
    if not client_id:
        raise ConfigError("Client ID is missing from the local config file.")
    return client_id
