"""Inspect ELF symbols and map addresses to C source lines via ARM binutils."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from sdk_common import detect_toolchain, load_config, resolve_path


def _resolve_elf(elf_arg: str | None, cfg: dict) -> Path:
    if elf_arg:
        p = Path(elf_arg).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"ELF not found: {p}")
        return p
    latest = resolve_path(cfg.get("artifacts_dir", "local/artifacts")) / "latest.json"
    data = json.loads(latest.read_text(encoding="utf-8"))
    return Path(data["artifact_dir"]) / data["artifacts"]["elf"]["file"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect ARM ELF symbols and addresses.")
    parser.add_argument("elf", nargs="?", help="Path to ELF (defaults to latest SDK build)")
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--addr", help="Resolve address (e.g. 0x80001234) using addr2line")
    parser.add_argument("--grep", help="Filter symbols by substring")
    parser.add_argument("--size", action="store_true", help="Print section sizes")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    tc = detect_toolchain(cfg)
    elf = _resolve_elf(args.elf, cfg)
    print(f"ELF: {elf}")

    if args.size:
        return subprocess.run([str(tc.size), str(elf)]).returncode

    if args.addr:
        return subprocess.run([str(tc.addr2line), "-e", str(elf), "-f", "-p", args.addr]).returncode

    res = subprocess.run([str(tc.nm), "-n", "-S", str(elf)], capture_output=True, text=True, check=True)
    lines = res.stdout.splitlines()
    if args.grep:
        needle = args.grep.lower()
        lines = [ln for ln in lines if needle in ln.lower()]
    for ln in lines:
        print(ln)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
