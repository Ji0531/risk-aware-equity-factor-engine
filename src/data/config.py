"""Configuration and environment helpers for local data pipelines."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:  # pragma: no cover - dependency installed in normal runs
    load_dotenv = None  # type: ignore[assignment]


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_UNIVERSE_CONFIG = REPO_ROOT / "configs" / "universe.yaml"
DEFAULT_DB_PATH = REPO_ROOT / "data" / "processed" / "research.duckdb"


def load_project_env(repo_root: str | Path | None = None) -> None:
    """Load .env from the repository root if python-dotenv is installed."""
    if load_dotenv is None:
        return
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    load_dotenv(root / ".env", override=False)


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Load a YAML file and require a dictionary payload."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Config file not found: {p}")
    payload = yaml.safe_load(p.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Expected YAML dictionary at {p}")
    return payload


def load_universe_config(path: str | Path = DEFAULT_UNIVERSE_CONFIG) -> dict[str, Any]:
    """Return a normalized universe config dictionary.

    Week 1 skeletons may store dates at the file root and tickers under either
    universe.seed_tickers or universe.mvp_tickers. This helper supports both shapes.
    """
    payload = load_yaml(path)
    universe = payload.get("universe")
    if not isinstance(universe, dict):
        raise ValueError(f"Missing top-level `universe` block in {path}")
    normalized = dict(universe)
    for key in ("start_date", "end_date", "route", "run_name"):
        if key in payload and key not in normalized:
            normalized[key] = payload[key]
    return normalized


def load_mvp_tickers(path: str | Path = DEFAULT_UNIVERSE_CONFIG) -> list[str]:
    """Return ordered tickers from configs/universe.yaml."""
    universe = load_universe_config(path)
    tickers = universe.get("mvp_tickers") or universe.get("seed_tickers")
    if not isinstance(tickers, list) or not all(isinstance(x, str) for x in tickers):
        raise ValueError("universe.seed_tickers or universe.mvp_tickers must be a list of ticker strings")
    return list(dict.fromkeys(t.strip().upper() for t in tickers if t.strip()))


def env_value(name: str, default: str | None = None, required: bool = False) -> str | None:
    """Read an environment variable with optional required validation."""
    value = os.getenv(name, default)
    if required and not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def default_db_path() -> Path:
    """Resolve database path from env or default."""
    load_project_env()
    configured = os.getenv("RISK_ENGINE_DB_PATH")
    return Path(configured) if configured else DEFAULT_DB_PATH
