"""Reproducibility metadata for ASSET-DSTE runs."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def git_revision(path: Path) -> str | None:
    try:
        return subprocess.check_output(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _kernel_records(model: dict, mission_path: Path | None) -> list[dict]:
    options = model.get("options", {})
    records = []
    for value in options.get("spice_kernels", []):
        path = Path(value)
        if mission_path and not path.is_absolute():
            path = mission_path.parent / path
        item = {"path": str(path.resolve())}
        if path.is_file():
            item.update({"exists": True, "sha256": sha256_file(path)})
        else:
            item["exists"] = False
        records.append(item)
    return records


def build_manifest(
    *,
    output_dir: Path,
    mission: dict | None,
    mission_path: Path | None,
    report: dict,
    seed_path: Path,
) -> dict:
    output_dir = output_dir.resolve()
    seed_path = seed_path.resolve()
    artifacts = []
    if output_dir.is_dir():
        artifacts = sorted(
            str(path.relative_to(output_dir))
            for path in output_dir.rglob("*")
            if path.is_file() and path.name != "run.manifest.json"
        )
    mission_path = mission_path.resolve() if mission_path else None
    return {
        "schema_version": 1,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "project": {
            "root": str(Path(__file__).resolve().parent),
            "git_revision": git_revision(Path(__file__).resolve().parent),
        },
        "runtime": {
            "python": sys.version,
            "asset_asrl": package_version("asset_asrl"),
            "spiceypy": package_version("spiceypy"),
        },
        "mission": {
            "path": str(mission_path) if mission_path else None,
            "resolved": mission,
        },
        "seed": {
            "path": str(seed_path),
            "exists": seed_path.is_file(),
            "sha256": sha256_file(seed_path) if seed_path.is_file() else None,
        },
        "spice_kernels": _kernel_records(
            (mission or {}).get("model", {}),
            mission_path,
        ),
        "solver_report": report,
        "artifacts": artifacts,
    }


def write_manifest(path: Path, manifest: dict) -> None:
    path.write_text(
        json.dumps(manifest, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
