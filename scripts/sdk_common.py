"""Shared configuration, hashing, and subprocess utilities for DSO2512G-SDK."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SDK_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = SDK_ROOT / "config" / "inputs.manifest.json"
DEFAULT_CONFIG_PATH = SDK_ROOT / "local" / "sdk.config.json"
EXAMPLE_CONFIG_PATH = SDK_ROOT / "config" / "sdk.config.example.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def load_inputs_manifest() -> dict[str, Any]:
    with MANIFEST_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def resolve_path(raw: str | os.PathLike[str], base: Path = SDK_ROOT) -> Path:
    p = Path(os.path.expandvars(str(raw)))
    if not p.is_absolute():
        p = (base / p).resolve()
    return p


def load_config(config_path: Path | None = None) -> dict[str, Any]:
    path = config_path or DEFAULT_CONFIG_PATH
    if not path.is_file():
        raise FileNotFoundError(
            f"SDK local config not found: {path}\n"
            f"Run Setup_Development.ps1 or copy {EXAMPLE_CONFIG_PATH} to {DEFAULT_CONFIG_PATH}."
        )
    with path.open("r", encoding="utf-8") as f:
        cfg = json.load(f)
    return cfg


def save_config(cfg: dict[str, Any], config_path: Path | None = None) -> Path:
    path = config_path or DEFAULT_CONFIG_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
        f.write("\n")
    return path


@dataclass
class ToolchainInfo:
    xpack_gcc_dir: Path
    gcc: Path
    ld: Path
    objcopy: Path
    objdump: Path
    size: Path
    nm: Path
    addr2line: Path
    make_exe: Path
    posix_bin_dir: Path | None
    gcc_version: str
    make_version: str


def _find_exe(directory: Path, stem: str) -> Path | None:
    for name in (f"{stem}.exe", stem):
        cand = directory / name
        if cand.is_file():
            return cand
    return None


def detect_toolchain(cfg: dict[str, Any]) -> ToolchainInfo:
    xpack_dir = resolve_path(cfg.get("xpack_gcc_dir", ""))
    bin_dir = xpack_dir / "bin"
    gcc = _find_exe(bin_dir, "arm-none-eabi-gcc")
    if gcc is None:
        which_gcc = shutil.which("arm-none-eabi-gcc")
        if which_gcc:
            gcc = Path(which_gcc)
            bin_dir = gcc.parent
            xpack_dir = bin_dir.parent
    if gcc is None:
        raise RuntimeError(
            f"arm-none-eabi-gcc not found in {bin_dir} or on PATH. "
            "Run Setup_Development.ps1 to configure the toolchain."
        )

    def req(stem: str) -> Path:
        p = _find_exe(bin_dir, stem)
        if p is None:
            raise RuntimeError(f"Required ARM binutils tool '{stem}' not found in {bin_dir}.")
        return p

    bt_dir = resolve_path(cfg.get("build_tools_dir", ""))
    make_exe = _find_exe(bt_dir / "bin", "make")
    if make_exe is None:
        which_make = shutil.which("make")
        if which_make:
            make_exe = Path(which_make)
    if make_exe is None:
        raise RuntimeError(
            f"GNU make not found in {bt_dir / 'bin'} or on PATH. "
            "Run Setup_Development.ps1 to configure xPack Windows Build Tools."
        )

    posix_bin: Path | None = None
    raw_posix = cfg.get("posix_bin_dir", "")
    if raw_posix:
        cand = resolve_path(raw_posix)
        if cand.is_dir():
            posix_bin = cand

    gcc_ver = subprocess.run(
        [str(gcc), "--version"], capture_output=True, text=True, check=True
    ).stdout.splitlines()[0].strip()
    make_ver = subprocess.run(
        [str(make_exe), "--version"], capture_output=True, text=True, check=True
    ).stdout.splitlines()[0].strip()

    return ToolchainInfo(
        xpack_gcc_dir=xpack_dir,
        gcc=gcc,
        ld=req("arm-none-eabi-ld"),
        objcopy=req("arm-none-eabi-objcopy"),
        objdump=req("arm-none-eabi-objdump"),
        size=req("arm-none-eabi-size"),
        nm=req("arm-none-eabi-nm"),
        addr2line=req("arm-none-eabi-addr2line"),
        make_exe=make_exe,
        posix_bin_dir=posix_bin,
        gcc_version=gcc_ver,
        make_version=make_ver,
    )


def build_env(tc: ToolchainInfo) -> dict[str, str]:
    env = os.environ.copy()
    path_parts = [str(tc.gcc.parent), str(tc.make_exe.parent)]
    if tc.posix_bin_dir:
        path_parts.append(str(tc.posix_bin_dir))
    # Ensure a real python3 shim directory is usable if present
    shim_dir = SDK_ROOT / "local" / "shims"
    if shim_dir.is_dir():
        path_parts.insert(0, str(shim_dir))
    env["PATH"] = os.pathsep.join(path_parts + [env.get("PATH", "")])
    return env


def git_info(repo_dir: Path) -> dict[str, Any]:
    if not (repo_dir / ".git").exists():
        return {"commit": "UNKNOWN", "short_commit": "UNKNOWN", "branch": "UNKNOWN", "dirty": True, "status": "not a git repository"}
    def run_git(*args: str) -> str:
        r = subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""
    commit = run_git("rev-parse", "HEAD") or "UNKNOWN"
    short_commit = commit[:12] if commit != "UNKNOWN" else "UNKNOWN"
    branch = run_git("symbolic-ref", "--short", "HEAD") or "DETACHED"
    status = run_git("status", "--porcelain")
    dirty = bool(status)
    return {
        "commit": commit,
        "short_commit": short_commit,
        "branch": branch,
        "dirty": dirty,
        "dirty_files": [line for line in status.splitlines() if line.strip()],
    }


def posix_path(p: Path) -> str:
    """Convert a Windows Path to forward-slash notation suitable for GNU Make."""
    return p.resolve().as_posix()


def prune_old_builds(artifacts_dir: Path, retain: int) -> list[str]:
    """Prune oldest timestamped build directories (never touches published/ or pinned folders)."""
    if retain <= 0 or not artifacts_dir.is_dir():
        return []
    candidates = sorted(
        [
            d for d in artifacts_dir.iterdir()
            if d.is_dir() and d.name.startswith("build_") and (d / "BUILD_MANIFEST.json").is_file()
        ],
        key=lambda d: d.stat().st_mtime,
        reverse=True,
    )
    removed: list[str] = []
    for old in candidates[retain:]:
        shutil.rmtree(old, ignore_errors=False)
        removed.append(old.name)
    return removed
