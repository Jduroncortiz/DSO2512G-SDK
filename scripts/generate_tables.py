"""Verify pinned local stock-derived input and generate build tables using firmware tools."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Any

from sdk_common import (
    SDK_ROOT,
    load_config,
    load_inputs_manifest,
    resolve_path,
    sha256_file,
)


def verify_stock_body(stock_body_path: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    spec = manifest["stock_body"]
    if not stock_body_path or not stock_body_path.is_file():
        raise FileNotFoundError(
            f"Stock application body not found: {stock_body_path}\n"
            f"Expected {spec['expected_size_bytes']} B, SHA-256 {spec['expected_sha256']}.\n"
            "Configure 'stock_body_path' in local/sdk.config.json or pass --stock-body."
        )
    actual_size = stock_body_path.stat().st_size
    expected_size = int(spec["expected_size_bytes"])
    if actual_size != expected_size:
        raise ValueError(
            f"Stock body size mismatch for {stock_body_path}: "
            f"got {actual_size} B, expected {expected_size} B."
        )
    actual_sha = sha256_file(stock_body_path)
    expected_sha = spec["expected_sha256"].lower()
    if actual_sha != expected_sha:
        raise ValueError(
            f"Stock body SHA-256 mismatch for {stock_body_path}:\n"
            f"  got:      {actual_sha}\n"
            f"  expected: {expected_sha}\n"
            "Refusing to generate stock-derived build tables from an unverified input."
        )
    return {
        "id": spec["id"],
        "path": str(stock_body_path.resolve()),
        "size_bytes": actual_size,
        "sha256": actual_sha,
        "verified": True,
    }


def generate_tables(
    fw_checkout: Path,
    stock_body_path: Path,
    python_exe: str = sys.executable,
    out_dir: Path | None = None,
) -> dict[str, Any]:
    manifest = load_inputs_manifest()
    stock_info = verify_stock_body(stock_body_path, manifest)

    target_dir = out_dir or (SDK_ROOT / "local" / "generated")
    target_dir.mkdir(parents=True, exist_ok=True)

    generated: dict[str, dict[str, Any]] = {}
    for entry in manifest["stock_body"]["generated_tables"]:
        tool_path = fw_checkout / entry["tool"]
        if not tool_path.is_file():
            if entry["required"]:
                raise FileNotFoundError(f"Required extractor tool missing in firmware checkout: {tool_path}")
            continue
        out_file = target_dir / Path(entry["output"]).name
        args = [a.replace("{output}", str(out_file)) for a in entry["args"]]
        cmd = [python_exe, "-I", str(tool_path), str(stock_body_path), *args]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(
                f"Failed to generate {entry['name']} via {tool_path}:\n"
                f"STDOUT: {res.stdout}\nSTDERR: {res.stderr}"
            )
        if not out_file.is_file() or out_file.stat().st_size == 0:
            raise RuntimeError(f"Extractor produced empty or missing file: {out_file}")
        generated[entry["name"]] = {
            "path": str(out_file.resolve()),
            "size_bytes": out_file.stat().st_size,
            "sha256": sha256_file(out_file),
            "tool": entry["tool"],
        }

    return {"stock_body": stock_info, "generated_tables": generated}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify stock body and generate local build tables.")
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--firmware", type=Path, default=None, help="Firmware checkout path")
    parser.add_argument("--stock-body", type=Path, default=None, help="Path to stock V2.0.5-III body (648160 B)")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory for generated .c tables")
    parser.add_argument("--verify-only", action="store_true", help="Only verify stock body hash")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    stock_body = args.stock_body or (resolve_path(cfg["stock_body_path"]) if cfg.get("stock_body_path") else None)
    if stock_body is None:
        print("ERROR: No stock_body_path configured. Set it in local/sdk.config.json or pass --stock-body.", file=sys.stderr)
        return 2

    manifest = load_inputs_manifest()
    if args.verify_only:
        info = verify_stock_body(stock_body, manifest)
        print(f"VERIFIED: {info['id']} ({info['size_bytes']} B, SHA-256 {info['sha256']})")
        return 0

    fw_dir = args.firmware or resolve_path(cfg["firmware_checkout"])
    result = generate_tables(fw_dir, stock_body, out_dir=args.out_dir)
    print(f"Stock body verified: {result['stock_body']['sha256']} ({result['stock_body']['size_bytes']} B)")
    for name, info in result["generated_tables"].items():
        print(f"  Generated {name}: {info['path']} ({info['size_bytes']} B, sha256={info['sha256'][:16]}...)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
