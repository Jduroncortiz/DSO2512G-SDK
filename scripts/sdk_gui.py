"""Lightweight Tkinter graphical development manager for DSO2512G-SDK.

Invokes the exact same CLI scripts (build_firmware.py, run_emulator.py) used by
the terminal and VS Code tasks. Does not implement an independent build system.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from sdk_common import SDK_ROOT, detect_toolchain, git_info, load_config, load_inputs_manifest, resolve_path, sha256_file


class SdkManagerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("DSO2512G-SDK Development Manager")
        self.root.geometry("920x680")
        self.root.minsize(760, 520)

        self.cfg = load_config()
        self.revisions = self._load_revisions()
        self.rev_var = tk.StringVar(value="")
        self.fw_var = tk.StringVar(value=str(resolve_path(self.cfg.get("firmware_checkout", ""))))
        self.variant_var = tk.StringVar(value="standard")
        self.clean_var = tk.BooleanVar(value=False)
        self.status_tc = tk.StringVar(value="Checking...")
        self.status_in = tk.StringVar(value="Checking...")
        self.status_fw = tk.StringVar(value="Checking...")
        self.status_bin = tk.StringVar(value="(no build yet)")

        self._build_ui()
        self.refresh_status()
        self.refresh_history()

    def _load_revisions(self) -> list[dict]:
        rev_file = SDK_ROOT / "config" / "firmware.revisions.json"
        if not rev_file.is_file():
            return []
        try:
            data = json.loads(rev_file.read_text(encoding="utf-8"))
            return [r for r in data.get("revisions", []) if r.get("checkout_path")]
        except Exception:
            return []

    def _on_revision_selected(self, _event=None) -> None:
        sel = self.rev_var.get()
        for r in self.revisions:
            if r.get("label") == sel:
                self.fw_var.set(str(resolve_path(r["checkout_path"])))
                self.refresh_status()
                return

    def _build_ui(self) -> None:
        top = ttk.LabelFrame(self.root, text="Environment & Source", padding=8)
        top.pack(fill="x", padx=10, pady=(8, 4))

        row = 0
        if self.revisions:
            ttk.Label(top, text="Firmware Baseline:").grid(row=row, column=0, sticky="w")
            labels = [r["label"] for r in self.revisions]
            rev_cb = ttk.Combobox(top, textvariable=self.rev_var, values=labels, state="readonly", width=65)
            rev_cb.grid(row=row, column=1, columnspan=2, sticky="ew", padx=6)
            rev_cb.bind("<<ComboboxSelected>>", self._on_revision_selected)
            cur_fw = str(resolve_path(self.cfg.get("firmware_checkout", "")))
            for r in self.revisions:
                if str(resolve_path(r["checkout_path"])) == cur_fw:
                    self.rev_var.set(r["label"])
                    break
            row += 1

        ttk.Label(top, text="Firmware Checkout:").grid(row=row, column=0, sticky="w")
        ttk.Entry(top, textvariable=self.fw_var, width=68).grid(row=row, column=1, sticky="ew", padx=6)
        ttk.Button(top, text="Browse...", command=self._browse_fw).grid(row=row, column=2)
        top.columnconfigure(1, weight=1)

        ttk.Label(top, text="Toolchain:").grid(row=row + 1, column=0, sticky="w", pady=(4, 0))
        ttk.Label(top, textvariable=self.status_tc).grid(row=row + 1, column=1, columnspan=2, sticky="w", padx=6, pady=(4, 0))

        ttk.Label(top, text="Stock Input:").grid(row=row + 2, column=0, sticky="w", pady=(2, 0))
        ttk.Label(top, textvariable=self.status_in).grid(row=row + 2, column=1, columnspan=2, sticky="w", padx=6, pady=(2, 0))

        ttk.Label(top, text="Source Rev:").grid(row=row + 3, column=0, sticky="w", pady=(2, 0))
        ttk.Label(top, textvariable=self.status_fw).grid(row=row + 3, column=1, columnspan=2, sticky="w", padx=6, pady=(2, 0))

        ttk.Label(top, text="Latest Binary:").grid(row=row + 4, column=0, sticky="w", pady=(2, 0))
        ttk.Label(top, textvariable=self.status_bin).grid(row=row + 4, column=1, columnspan=2, sticky="w", padx=6, pady=(2, 0))

        ctrl = ttk.LabelFrame(self.root, text="Build & Run Controls", padding=8)
        ctrl.pack(fill="x", padx=10, pady=4)

        ttk.Radiobutton(ctrl, text="Standard", variable=self.variant_var, value="standard").pack(side="left", padx=(0, 8))
        ttk.Radiobutton(ctrl, text="DIAG (-DV10_DIAG)", variable=self.variant_var, value="diag").pack(side="left", padx=(0, 12))
        ttk.Checkbutton(ctrl, text="Clean build", variable=self.clean_var).pack(side="left", padx=(0, 16))

        ttk.Button(ctrl, text="Build", command=lambda: self._run_build(launch_after=False)).pack(side="left", padx=4)
        ttk.Button(ctrl, text="Build & Run", command=lambda: self._run_build(launch_after=True)).pack(side="left", padx=4)
        ttk.Button(ctrl, text="Run Emulator", command=self._run_emulator).pack(side="left", padx=4)
        ttk.Button(ctrl, text="Open VS Code", command=self._open_vscode).pack(side="left", padx=4)
        ttk.Button(ctrl, text="Refresh", command=self._refresh_all).pack(side="right", padx=4)

        paned = ttk.PanedWindow(self.root, orient="vertical")
        paned.pack(fill="both", expand=True, padx=10, pady=(4, 10))

        hist_frame = ttk.LabelFrame(paned, text="Build History", padding=6)
        cols = ("build_id", "variant", "status", "size", "sha256")
        self.hist = ttk.Treeview(hist_frame, columns=cols, show="headings", height=6)
        self.hist.heading("build_id", text="Build ID")
        self.hist.heading("variant", text="Variant")
        self.hist.heading("status", text="Status")
        self.hist.heading("size", text="Size (B)")
        self.hist.heading("sha256", text="BIN SHA-256 (prefix)")
        self.hist.column("build_id", width=290)
        self.hist.column("variant", width=80)
        self.hist.column("status", width=70)
        self.hist.column("size", width=85)
        self.hist.column("sha256", width=220)
        self.hist.pack(fill="both", expand=True)
        paned.add(hist_frame, weight=1)

        out_frame = ttk.LabelFrame(paned, text="Console Output", padding=6)
        self.console = scrolledtext.ScrolledText(out_frame, wrap="word", font=("Consolas", 9), height=14)
        self.console.pack(fill="both", expand=True)
        paned.add(out_frame, weight=2)

    def _log(self, text: str) -> None:
        self.root.after(0, lambda: (self.console.insert("end", text), self.console.see("end")))

    def _browse_fw(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.fw_var.get() or str(SDK_ROOT))
        if chosen:
            self.fw_var.set(chosen)
            self.refresh_status()

    def _refresh_all(self) -> None:
        self.refresh_status()
        self.refresh_history()

    def refresh_status(self) -> None:
        try:
            tc = detect_toolchain(self.cfg)
            self.status_tc.set(f"OK — {tc.gcc_version} | {tc.make_version}")
        except Exception as exc:
            self.status_tc.set(f"MISSING — {exc}")

        try:
            manifest = load_inputs_manifest()
            sb = resolve_path(self.cfg.get("stock_body_path", ""))
            if sb.is_file() and sha256_file(sb) == manifest["stock_body"]["expected_sha256"].lower():
                self.status_in.set(f"OK — {sb.name} (SHA-256 verified)")
            else:
                self.status_in.set(f"INVALID/MISSING — {sb}")
        except Exception as exc:
            self.status_in.set(f"ERROR — {exc}")

        fw_path = Path(self.fw_var.get())
        if fw_path.is_dir():
            gi = git_info(fw_path)
            dirty = "DIRTY" if gi["dirty"] else "clean"
            self.status_fw.set(f"{gi['branch']} @ {gi['short_commit']} ({dirty})")
        else:
            self.status_fw.set("Checkout directory not found")

        art_dir = resolve_path(self.cfg.get("artifacts_dir", "local/artifacts"))
        latest = art_dir / "latest.json"
        if latest.is_file():
            try:
                data = json.loads(latest.read_text(encoding="utf-8"))
                b = data["artifacts"]["bin"]
                self.status_bin.set(f"{data['variant']} | {b['size_bytes']} B | {b['sha256'][:24]}...")
            except Exception:
                self.status_bin.set("(unreadable latest.json)")

    def refresh_history(self) -> None:
        for item in self.hist.get_children():
            self.hist.delete(item)
        art_dir = resolve_path(self.cfg.get("artifacts_dir", "local/artifacts"))
        if not art_dir.is_dir():
            return
        dirs = sorted(
            [d for d in art_dir.iterdir() if d.is_dir() and d.name.startswith("build_")],
            key=lambda d: d.stat().st_mtime,
            reverse=True,
        )
        for d in dirs[:25]:
            mf = d / "BUILD_MANIFEST.json"
            if not mf.is_file():
                continue
            try:
                m = json.loads(mf.read_text(encoding="utf-8"))
                b = m.get("artifacts", {}).get("bin", {})
                self.hist.insert("", "end", values=(
                    m.get("build_id", d.name),
                    m.get("variant", "?"),
                    m.get("status", "?"),
                    b.get("size_bytes", "-"),
                    b.get("sha256", "-")[:20],
                ))
            except Exception:
                continue

    def _run_subprocess(self, cmd: list[str], on_ok=None) -> None:
        self._log(f"\n> {' '.join(cmd)}\n")

        def worker() -> None:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            assert proc.stdout is not None
            for line in proc.stdout:
                self._log(line)
            rc = proc.wait()
            self._log(f"[exit code {rc}]\n")
            self.root.after(0, self._refresh_all)
            if rc == 0 and on_ok:
                self.root.after(0, on_ok)
            elif rc != 0:
                self.root.after(0, lambda: messagebox.showerror("DSO2512G-SDK", f"Command failed (exit {rc}). See Console Output."))

        threading.Thread(target=worker, daemon=True).start()

    def _run_build(self, launch_after: bool) -> None:
        cmd = [
            sys.executable,
            str(SDK_ROOT / "scripts" / "build_firmware.py"),
            "--firmware", self.fw_var.get(),
            "--variant", self.variant_var.get(),
        ]
        if self.clean_var.get():
            cmd.append("--clean")
        cb = self._run_emulator if launch_after else None
        self._run_subprocess(cmd, on_ok=cb)

    def _run_emulator(self) -> None:
        cmd = [
            sys.executable,
            str(SDK_ROOT / "scripts" / "run_emulator.py"),
            "--variant", self.variant_var.get(),
            "--gui",
        ]
        self._log(f"\n> Launching emulator GUI: {' '.join(cmd)}\n")
        subprocess.Popen(cmd)

    def _open_vscode(self) -> None:
        ws = SDK_ROOT / "vscode" / "DSO2512G.code-workspace"
        subprocess.Popen(["code", str(ws)], shell=True)


def main() -> int:
    root = tk.Tk()
    SdkManagerApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
