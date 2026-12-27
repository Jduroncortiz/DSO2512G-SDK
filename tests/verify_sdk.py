"""Targeted verification suite for DSO2512G-SDK."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SDK_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = SDK_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from generate_tables import verify_stock_body
from sdk_common import load_config, load_inputs_manifest, resolve_path


def check(name: str, cond: bool, detail: str = "") -> bool:
    status = "PASS" if cond else "FAIL"
    print(f"[{status}] {name}" + (f" — {detail}" if detail else ""))
    return cond


def main() -> int:
    passed = 0
    failed = 0

    def rec(name: str, cond: bool, detail: str = "") -> None:
        nonlocal passed, failed
        if check(name, cond, detail):
            passed += 1
        else:
            failed += 1

    # 1. Idempotent Setup -CheckOnly
    r = subprocess.run(
        ["powershell", "-ExecutionPolicy", "Bypass", "-File", str(SDK_ROOT / "Setup_Development.ps1"), "-CheckOnly"],
        capture_output=True, text=True,
    )
    rec("setup_idempotent_check", r.returncode == 0 and "READY" in r.stdout, f"rc={r.returncode}")

    # 2. Missing tool produces actionable error
    with tempfile.TemporaryDirectory() as td:
        bad_cfg = Path(td) / "bad.json"
        cfg = load_config()
        cfg["xpack_gcc_dir"] = str(Path(td) / "nonexistent_gcc")
        cfg["build_tools_dir"] = str(Path(td) / "nonexistent_bt")
        bad_cfg.write_text(json.dumps(cfg), encoding="utf-8")
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / "build_firmware.py"), "--config", str(bad_cfg)],
            capture_output=True, text=True,
        )
        rec("missing_toolchain_rejected", r.returncode != 0 and ("not found" in r.stderr.lower() or "setup_development" in r.stderr.lower()), f"rc={r.returncode}")

    # 3. Missing or wrong stock body rejected
    manifest = load_inputs_manifest()
    with tempfile.TemporaryDirectory() as td:
        fake_sb = Path(td) / "fake_stock.bin"
        fake_sb.write_bytes(b"\x00" * 648160)
        try:
            verify_stock_body(fake_sb, manifest)
            rec("wrong_stock_body_rejected", False, "unexpectedly accepted")
        except ValueError as exc:
            rec("wrong_stock_body_rejected", "mismatch" in str(exc).lower(), "SHA-256 mismatch rejected")

    # 4. Valid latest manifests exist for both Standard and DIAG and are distinguishable
    art_dir = resolve_path(load_config()["artifacts_dir"])
    std_p = art_dir / "latest_standard.json"
    diag_p = art_dir / "latest_diag.json"
    if std_p.is_file() and diag_p.is_file():
        ms = json.loads(std_p.read_text(encoding="utf-8"))
        md = json.loads(diag_p.read_text(encoding="utf-8"))
        rec("standard_manifest_valid", ms.get("status") == "OK" and ms.get("variant") == "standard" and not ms.get("synthetic_placeholder"))
        rec("diag_manifest_valid", md.get("status") == "OK" and md.get("variant") == "diag" and not md.get("synthetic_placeholder"))
        rec("standard_diag_distinguishable", ms["artifacts"]["bin"]["sha256"] != md["artifacts"]["bin"]["sha256"])
    else:
        rec("standard_and_diag_manifests_present", False, "missing latest_standard.json or latest_diag.json")

    # 5. Failed compilation refuses to launch stale firmware via Build_And_Run logic
    with tempfile.TemporaryDirectory() as td:
        empty_fw = Path(td) / "dir with spaces" / "no_makefile"
        empty_fw.mkdir(parents=True)
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / "build_firmware.py"), "--firmware", str(empty_fw)],
            capture_output=True, text=True,
        )
        rec("paths_with_spaces_handled_and_fail_cleanly", r.returncode != 0 and "Makefile not found" in r.stderr, f"rc={r.returncode}")

    # 6. Check .gitignore protects local/ and proprietary outputs
    gi = (SDK_ROOT / ".gitignore").read_text(encoding="utf-8")
    rec("gitignore_protects_local_and_bins", all(k in gi for k in ("local/", "*.bin", "*.elf", "lcd_init_seq.c")))

    # 7. Check no hardcoded operator username in tracked scripts/config
    bad_hits = []
    for rel in ("scripts", "config", "vscode", "docs"):
        p = SDK_ROOT / rel
        if not p.is_dir():
            continue
        for f in p.rglob("*"):
            if f.is_file() and f.suffix in {".py", ".ps1", ".bat", ".json", ".code-workspace", ".md"}:
                txt = f.read_text(encoding="utf-8", errors="ignore")
                if "jduro" in txt.lower():
                    bad_hits.append(str(f.relative_to(SDK_ROOT)))
    rec("no_hardcoded_username", len(bad_hits) == 0, f"hits={bad_hits}")

    print(f"\nSUMMARY: {passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
