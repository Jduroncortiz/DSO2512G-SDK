"""Launch DSO2512G-Emulator with the latest built firmware or an explicit image."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from sdk_common import SDK_ROOT, load_config, resolve_path, sha256_file


def load_profile(profile_id: str, cfg: dict, artifacts_dir: Path) -> tuple[Path, str | None, dict]:
    prof_file = SDK_ROOT / "config" / "launch.profiles.json"
    if not prof_file.is_file():
        raise FileNotFoundError(f"Launch profiles file not found: {prof_file}")
    data = json.loads(prof_file.read_text(encoding="utf-8"))
    for p in data.get("profiles", []):
        if p.get("id") == profile_id:
            if p.get("use_latest"):
                fw_path, sha = resolve_latest_firmware(artifacts_dir, p["use_latest"])
                return fw_path, sha, p
            if p.get("artifact_path"):
                fw_path = resolve_path(p["artifact_path"])
                if not fw_path.is_file():
                    raise FileNotFoundError(f"Profile '{profile_id}' artifact missing: {fw_path}")
                return fw_path, p.get("expected_sha256"), p
            if p.get("config_path_key"):
                raw = cfg.get(p["config_path_key"], "")
                if not raw:
                    raise ValueError(
                        f"Profile '{profile_id}' requires '{p['config_path_key']}' in local/sdk.config.json."
                    )
                fw_path = resolve_path(raw)
                if not fw_path.is_file():
                    raise FileNotFoundError(f"Profile '{profile_id}' binary not found: {fw_path}")
                return fw_path, p.get("expected_sha256"), p
            raise ValueError(f"Profile '{profile_id}' has no firmware source defined.")
    avail = [p.get("id") for p in data.get("profiles", [])]
    raise ValueError(f"Unknown launch profile '{profile_id}'. Available: {', '.join(avail)}")


def resolve_latest_firmware(artifacts_dir: Path, variant: str | None = None) -> tuple[Path, str | None]:
    fname = f"latest_{variant}.json" if variant else "latest.json"
    p = artifacts_dir / fname
    if not p.is_file():
        raise FileNotFoundError(
            f"No latest build manifest found at {p}. Run Build_V10.bat or Build_V10_DIAG.bat first."
        )
    data = json.loads(p.read_text(encoding="utf-8"))
    if data.get("status") != "OK":
        raise RuntimeError(f"Latest build manifest is not OK (status={data.get('status')}). Refusing to launch.")
    if data.get("synthetic_placeholder"):
        raise RuntimeError("Refusing to auto-launch a synthetic placeholder build.")
    art_dir = Path(data["artifact_dir"])
    bin_file = art_dir / data["artifacts"]["bin"]["file"]
    if not bin_file.is_file():
        raise FileNotFoundError(f"Firmware binary listed in manifest is missing: {bin_file}")
    return bin_file, data["artifacts"]["bin"]["sha256"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Launch DSO2512G Emulator via DSO2512G-SDK.")
    parser.add_argument("firmware", nargs="?", help="Path to .bin/.elf (defaults to latest SDK build)")
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--variant", choices=["standard", "diag"], default=None, help="Select latest build variant")
    parser.add_argument("--profile", default=None, help="Launch profile ID from config/launch.profiles.json")
    parser.add_argument("--gui", action="store_true", help="Launch emulator Tkinter GUI")
    parser.add_argument("--board", default=None, help="Board profile (default from config)")
    parser.add_argument("--signal", choices=["sine", "dc"], default=None, help="Virtual signal source")
    parser.add_argument("--max-insns", type=int, default=2_000_000, help="CLI instruction limit")
    parser.add_argument("--permissive-mmio", action="store_true", help="Allow unmapped MMIO logging instead of halt")
    parser.add_argument("--trace-level", choices=["full", "uart-only", "off"], default="uart-only")
    parser.add_argument("--screenshot", type=Path, default=None, help="Export LCD framebuffer PPM")
    parser.add_argument("--trace-json", type=Path, default=None, help="Export JSON trace")
    parser.add_argument("--trace-txt", type=Path, default=None, help="Export text trace")
    parser.add_argument("--log", type=Path, default=None, help="Save emulator stdout/stderr to log file")
    parser.add_argument("--emulator-dir", type=Path, default=None, help="Override emulator checkout directory")
    parser.add_argument("--sha256", default=None, help="Expected firmware SHA-256")
    parser.add_argument("--disasm", action="store_true")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    artifacts_dir = resolve_path(cfg.get("artifacts_dir", "local/artifacts"))
    logs_dir = resolve_path(cfg.get("logs_dir", "local/logs"))
    emu_dir = args.emulator_dir or resolve_path(cfg["emulator_checkout"])
    emu_src = emu_dir / "src"
    if not (emu_src / "dso_emu").is_dir():
        raise FileNotFoundError(f"Emulator package not found at {emu_src / 'dso_emu'}")

    emu_py = resolve_path(cfg["emulator_python"])
    if not emu_py.is_file():
        raise FileNotFoundError(f"Emulator Python venv executable not found: {emu_py}")

    expected_sha = args.sha256
    prof_meta: dict = {}
    if args.profile:
        fw_path, prof_sha, prof_meta = load_profile(args.profile, cfg, artifacts_dir)
        expected_sha = expected_sha or prof_sha
    elif args.firmware:
        fw_path = Path(args.firmware).resolve()
        if not fw_path.is_file():
            raise FileNotFoundError(f"Firmware file not found: {fw_path}")
    else:
        fw_path, expected_sha = resolve_latest_firmware(artifacts_dir, args.variant)

    actual_sha = sha256_file(fw_path)
    if expected_sha and actual_sha != expected_sha.lower():
        raise RuntimeError(
            f"Firmware SHA-256 mismatch for {fw_path}:\n  got:      {actual_sha}\n  expected: {expected_sha}"
        )

    board = args.board or prof_meta.get("board") or cfg.get("default_board", "v10.1.1-iii")
    signal = args.signal or prof_meta.get("signal") or cfg.get("default_signal", "sine")
    permissive = args.permissive_mmio or bool(prof_meta.get("permissive_mmio", False))
    trace_level = args.trace_level if args.trace_level != "uart-only" else prof_meta.get("trace_level", "uart-only")

    cmd = [str(emu_py), "-m", "dso_emu"]
    if args.gui:
        cmd.extend([str(fw_path), "--gui", "--board", board])
        if permissive:
            cmd.append("--permissive-mmio")
        if expected_sha:
            cmd.extend(["--sha256", expected_sha])
    else:
        cmd.extend([
            str(fw_path),
            "--board", board,
            "--signal", signal,
            "--max-insns", str(args.max_insns),
            "--trace-level", trace_level,
        ])
        if expected_sha:
            cmd.extend(["--sha256", expected_sha])
        if permissive:
            cmd.append("--permissive-mmio")
        if args.disasm:
            cmd.append("--disasm")
        if args.screenshot:
            args.screenshot.parent.mkdir(parents=True, exist_ok=True)
            cmd.extend(["--screenshot", str(args.screenshot)])
        if args.trace_json:
            args.trace_json.parent.mkdir(parents=True, exist_ok=True)
            cmd.extend(["--trace-json", str(args.trace_json)])
        if args.trace_txt:
            args.trace_txt.parent.mkdir(parents=True, exist_ok=True)
            cmd.extend(["--trace-txt", str(args.trace_txt)])

    env = os.environ.copy()
    # Explicitly point PYTHONPATH to the selected emulator checkout so we never accidentally import another tree
    env["PYTHONPATH"] = str(emu_src)

    print(f"Emulator : {emu_dir}")
    print(f"Python   : {emu_py}")
    print(f"Firmware : {fw_path} (SHA-256 {actual_sha})")

    if args.gui:
        proc = subprocess.run(cmd, env=env)
        return proc.returncode

    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = args.log or (logs_dir / f"emu_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.log")
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True)
    output = proc.stdout + (("\n--- STDERR ---\n" + proc.stderr) if proc.stderr else "")
    log_file.write_text(output, encoding="utf-8")
    print(output, end="")
    print(f"\nExecution log saved: {log_file}")
    return proc.returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
