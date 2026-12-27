"""Build native V10 firmware (Standard or DIAG) using existing firmware Makefiles."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from generate_tables import generate_tables
from sdk_common import (
    SDK_ROOT,
    build_env,
    detect_toolchain,
    git_info,
    load_config,
    posix_path,
    prune_old_builds,
    resolve_path,
    sha256_file,
)


def parse_elf_metadata(elf_path: Path, nm_exe: Path, readelf_or_objdump: Path) -> dict[str, Any]:
    """Extract entry point, key section addresses, and memory layout symbols from ELF."""
    entry = None
    hdr = subprocess.run([str(readelf_or_objdump), "-f", str(elf_path)], capture_output=True, text=True)
    if hdr.returncode == 0:
        m = re.search(r"start address\s+(0x[0-9a-fA-F]+)", hdr.stdout)
        if m:
            entry = m.group(1)

    layout: dict[str, str] = {}
    nm_res = subprocess.run([str(nm_exe), "-n", str(elf_path)], capture_output=True, text=True)
    if nm_res.returncode == 0:
        for line in nm_res.stdout.splitlines():
            parts = line.split()
            if len(parts) == 3 and parts[2] in {
                "_start", "__bss_start", "__bss_end", "__ttb", "__image_end",
                "__stack_bottom", "__stack_top", "__exc_stacks_low",
            }:
                layout[parts[2]] = "0x" + parts[0]

    return {"entry_point": entry, "layout_symbols": layout}


def generate_compile_commands(
    build_log: str,
    fw_v10_dir: Path,
    out_path: Path,
) -> int:
    """Parse actual GCC compile commands from make log into compile_commands.json."""
    entries: list[dict[str, Any]] = []
    for line in build_log.splitlines():
        s = line.strip()
        if "arm-none-eabi-gcc" not in s or " -c " not in s or " -o " not in s:
            continue
        # Extract source file ending with .c or .S
        m_src = re.search(r"\s([^\s]+\.(?:c|S))\s+-o\s+", s)
        if not m_src:
            continue
        rel_src = m_src.group(1)
        abs_src = (fw_v10_dir / rel_src).resolve()
        entries.append({
            "directory": str(fw_v10_dir.resolve()),
            "command": s,
            "file": str(abs_src),
        })
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)
        f.write("\n")
    return len(entries)


def run_build(
    *,
    fw_checkout: Path,
    variant: str = "standard",
    clean: bool = False,
    stock_body: Path | None = None,
    config_path: Path | None = None,
    publish_name: str | None = None,
    target: str = "v10_app",
) -> dict[str, Any]:
    cfg = load_config(config_path)
    tc = detect_toolchain(cfg)
    env = build_env(tc)

    # Ensure python3 shim exists on Windows so Makefile rules calling `python3` work without global PATH changes
    py_exe = shutil.which(cfg.get("python_exe", "python")) or sys.executable
    shim_dir = SDK_ROOT / "local" / "shims"
    shim_dir.mkdir(parents=True, exist_ok=True)
    py3_shim = shim_dir / "python3.cmd"
    py3_shim.write_text(f'@echo off\r\n"{py_exe}" %*\r\n', encoding="utf-8")
    env["PATH"] = str(shim_dir) + os.pathsep + env["PATH"]

    fw_v10_dir = fw_checkout / "v10_firmware"
    if not (fw_v10_dir / "Makefile").is_file():
        raise FileNotFoundError(f"Firmware Makefile not found: {fw_v10_dir / 'Makefile'}")

    sb_path = stock_body or (resolve_path(cfg["stock_body_path"]) if cfg.get("stock_body_path") else None)
    if sb_path is None:
        raise ValueError(
            "No stock_body_path configured. Genuine native V10 firmware requires the pinned "
            "stock V2.0.5-III application body (648160 B). Synthetic placeholder builds are refused."
        )

    # Verify stock body and generate stock-derived C tables into SDK-owned dir
    # (and pass their paths to Make via LCD_INIT_SEQ / INTERP_TAB / GEN_ROM so we don't mutate repo tracked files)
    tables = generate_tables(fw_checkout, sb_path, python_exe=py_exe)

    variant_norm = variant.lower()
    if variant_norm not in {"standard", "diag"}:
        raise ValueError(f"Unknown variant '{variant}'. Use 'standard' or 'diag'.")

    # Keep make object directories isolated inside SDK-owned local/build_cache/<checkout_name>/<variant>
    # so concurrent builds or other checkouts never collide.
    cache_tag = re.sub(r"[^A-Za-z0-9._-]", "_", fw_checkout.name)
    out_obj_dir = SDK_ROOT / "local" / "build_cache" / cache_tag / variant_norm
    if clean and out_obj_dir.exists():
        shutil.rmtree(out_obj_dir)
    out_obj_dir.mkdir(parents=True, exist_ok=True)

    # Copy verified generated tables into checkout's gitignored stock_derived/generated/
    # (relative paths are required because Makefile uses $(patsubst %.c,$(OUT)/%.o,$(APP_SRCS));
    # Windows drive letters with ':' inside $(OUT)/ would be invalid filenames).
    gen_dest = fw_v10_dir / "stock_derived" / "generated"
    gen_dest.mkdir(parents=True, exist_ok=True)
    for tbl_info in tables["generated_tables"].values():
        src_tbl = Path(tbl_info["path"])
        shutil.copy2(src_tbl, gen_dest / src_tbl.name)

    make_out = posix_path(out_obj_dir)
    make_xpack = posix_path(tc.xpack_gcc_dir)
    make_stock = posix_path(sb_path)

    cmd = [
        str(tc.make_exe),
        "-C", str(fw_v10_dir),
        f"XPACK_DIR={make_xpack}",
        f"OUT={make_out}",
        f"STOCK_BODY={make_stock}",
    ]
    if variant_norm == "diag":
        cmd.append("EXTRA_CFLAGS=-DV10_DIAG")
    cmd.extend([target, "undef-app" if target == "v10_app" else "undef"])

    ts = datetime.now(timezone.utc)
    ts_id = ts.strftime("%Y%m%dT%H%M%SZ")
    ginfo = git_info(fw_checkout)
    dirty_tag = "dirty" if ginfo["dirty"] else "clean"
    build_id = f"build_{ts_id}_{variant_norm}_{ginfo['short_commit']}_{dirty_tag}"
    artifacts_root = resolve_path(cfg.get("artifacts_dir", "local/artifacts"))
    artifact_dir = artifacts_root / build_id
    artifact_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True)
    duration_s = round(time.perf_counter() - t0, 3)

    full_log = (
        f"=== DSO2512G-SDK Build Log ===\n"
        f"Build ID  : {build_id}\n"
        f"Timestamp : {ts.isoformat()}\n"
        f"Variant   : {variant_norm}\n"
        f"Checkout  : {fw_checkout}\n"
        f"Commit    : {ginfo['commit']} ({dirty_tag})\n"
        f"Command   : {' '.join(cmd)}\n"
        f"Duration  : {duration_s} s\n"
        f"Exit code : {proc.returncode}\n"
        f"\n--- STDOUT ---\n{proc.stdout}\n"
        f"\n--- STDERR ---\n{proc.stderr}\n"
    )
    log_path = artifact_dir / "build.log"
    log_path.write_text(full_log, encoding="utf-8")

    # Never keep partial/stale firmware as valid on failure
    if proc.returncode != 0:
        # Remove any stale latest marker? No, leave previous successful latest untouched,
        # but write a clear FAILED marker in this failed build directory and return nonzero.
        fail_manifest = {
            "build_id": build_id,
            "status": "FAILED",
            "exit_code": proc.returncode,
            "timestamp_utc": ts.isoformat(),
            "duration_s": duration_s,
            "variant": variant_norm,
            "firmware_source": ginfo,
            "checkout_path": str(fw_checkout.resolve()),
            "toolchain": {"gcc": tc.gcc_version, "make": tc.make_version},
            "log": str(log_path),
        }
        (artifact_dir / "BUILD_MANIFEST.json").write_text(json.dumps(fail_manifest, indent=2) + "\n", encoding="utf-8")
        raise RuntimeError(
            f"Build FAILED (exit {proc.returncode}) in {duration_s}s.\n"
            f"Log: {log_path}\n"
            f"--- Tail of STDERR ---\n{proc.stderr[-1200:]}"
        )

    # Copy build outputs into artifact directory
    bin_src = out_obj_dir / f"{target}.bin"
    elf_src = out_obj_dir / f"{target}.elf"
    map_src = out_obj_dir / f"{target}.map"
    dis_src = out_obj_dir / f"{target}.dis"
    undef_src = out_obj_dir / ("undefined_app.txt" if target == "v10_app" else "undefined.txt")

    if not bin_src.is_file() or not elf_src.is_file():
        raise RuntimeError(f"Build exited 0 but expected outputs missing in {out_obj_dir}")

    bin_dst = artifact_dir / f"{target}.bin"
    elf_dst = artifact_dir / f"{target}.elf"
    shutil.copy2(bin_src, bin_dst)
    shutil.copy2(elf_src, elf_dst)
    if map_src.is_file():
        shutil.copy2(map_src, artifact_dir / f"{target}.map")
    if dis_src.is_file():
        shutil.copy2(dis_src, artifact_dir / f"{target}.dis")
    if undef_src.is_file():
        shutil.copy2(undef_src, artifact_dir / undef_src.name)

    # Generate symbols table (nm -n)
    sym_res = subprocess.run([str(tc.nm), "-n", str(elf_dst)], capture_output=True, text=True)
    sym_dst = artifact_dir / f"{target}.symbols.txt"
    sym_dst.write_text(sym_res.stdout, encoding="utf-8")

    # Generate SHA256SUMS
    bin_sha = sha256_file(bin_dst)
    elf_sha = sha256_file(elf_dst)
    sha_lines = [f"{bin_sha}  {bin_dst.name}", f"{elf_sha}  {elf_dst.name}"]
    (artifact_dir / "SHA256SUMS").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")

    # Generate compile_commands.json (for VS Code IntelliSense)
    cc_count = generate_compile_commands(proc.stdout, fw_v10_dir, artifact_dir / "compile_commands.json")
    # Update SDK local compile_commands.json convenience copy
    shutil.copy2(artifact_dir / "compile_commands.json", SDK_ROOT / "local" / "compile_commands.json")

    elf_meta = parse_elf_metadata(elf_dst, tc.nm, tc.objdump)

    manifest = {
        "schema_version": 1,
        "build_id": build_id,
        "status": "OK",
        "timestamp_utc": ts.isoformat(),
        "duration_s": duration_s,
        "target": target,
        "variant": variant_norm,
        "clean": clean,
        "synthetic_placeholder": False,
        "checkout_path": str(fw_checkout.resolve()),
        "firmware_source": ginfo,
        "toolchain": {
            "xpack_gcc_dir": str(tc.xpack_gcc_dir),
            "gcc": tc.gcc_version,
            "make": tc.make_version,
        },
        "build_inputs": tables,
        "entry_point": elf_meta["entry_point"],
        "memory_layout": elf_meta["layout_symbols"],
        "artifacts": {
            "bin": {"file": bin_dst.name, "size_bytes": bin_dst.stat().st_size, "sha256": bin_sha},
            "elf": {"file": elf_dst.name, "size_bytes": elf_dst.stat().st_size, "sha256": elf_sha},
            "map": f"{target}.map" if map_src.is_file() else None,
            "symbols": sym_dst.name,
            "log": log_path.name,
            "compile_commands_entries": cc_count,
        },
        "artifact_dir": str(artifact_dir.resolve()),
    }
    (artifact_dir / "BUILD_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Update latest pointer
    latest_path = artifacts_root / f"latest_{variant_norm}.json"
    latest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (artifacts_root / "latest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Optional named publish copy (never auto-pruned!)
    if publish_name:
        pub_dir = artifacts_root / "published" / publish_name
        pub_dir.mkdir(parents=True, exist_ok=True)
        suffix = "_DIAG" if variant_norm == "diag" else ""
        shutil.copy2(bin_dst, pub_dir / f"{target}{suffix}.bin")
        shutil.copy2(elf_dst, pub_dir / f"{target}{suffix}.elf")
        if map_src.is_file():
            shutil.copy2(map_src, pub_dir / f"{target}{suffix}.map")
        shutil.copy2(sym_dst, pub_dir / f"{target}{suffix}.symbols.txt")
        shutil.copy2(log_path, pub_dir / f"build{suffix}.log")
        shutil.copy2(artifact_dir / "BUILD_MANIFEST.json", pub_dir / f"BUILD_MANIFEST{suffix}.json")

    retain = int(cfg.get("retained_builds", 10))
    prune_old_builds(artifacts_root, retain)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build native V10 firmware via DSO2512G-SDK.")
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--firmware", type=Path, default=None, help="Firmware checkout path")
    parser.add_argument("--variant", choices=["standard", "diag"], default="standard")
    parser.add_argument("--clean", action="store_true", help="Clean object cache before compiling")
    parser.add_argument("--stock-body", type=Path, default=None, help="Override stock_body.bin path")
    parser.add_argument("--publish", default=None, help="Also copy artifacts to local/artifacts/published/<name>")
    parser.add_argument("--target", default="v10_app", choices=["v10_app", "lcd_bringup"])
    parser.add_argument("--json", action="store_true", help="Print build manifest JSON to stdout")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    fw_dir = args.firmware or resolve_path(cfg["firmware_checkout"])
    manifest = run_build(
        fw_checkout=fw_dir,
        variant=args.variant,
        clean=args.clean,
        stock_body=args.stock_body,
        config_path=args.config,
        publish_name=args.publish,
        target=args.target,
    )
    if args.json:
        print(json.dumps(manifest, indent=2))
    else:
        b = manifest["artifacts"]["bin"]
        e = manifest["artifacts"]["elf"]
        src = manifest["firmware_source"]
        print(f"BUILD OK   : {manifest['build_id']} ({manifest['duration_s']} s)")
        print(f"Source     : {src['commit']} ({src['branch']}, dirty={src['dirty']})")
        print(f"Variant    : {manifest['variant']} | Target: {manifest['target']}")
        print(f"BIN        : {b['size_bytes']} B | SHA-256 {b['sha256']}")
        print(f"ELF        : {e['size_bytes']} B | SHA-256 {e['sha256']}")
        print(f"Entry      : {manifest['entry_point']}")
        print(f"Artifacts  : {manifest['artifact_dir']}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
