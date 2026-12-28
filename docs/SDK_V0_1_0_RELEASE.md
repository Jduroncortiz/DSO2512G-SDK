# DSO2512G-SDK v0.1.0 — Stable Release Guide

**Status:** Stable Release (`v0.1.0`) — entering maintenance mode pending operator acceptance.

## 1. Repository & Baseline Distinction

| Path | Role | Baseline |
|---|---|---|
| `C:\GitHub\DSO2512G-Firmware-public` | **Canonical published firmware repo** | `develop` @ `d0ab6a5` |
| `C:\GitHub\DSO2512G-Firmware` | Preserved historical workspace (archive) | `develop` @ `9deb0b6` |
| `C:\GitHub\DSO2512G-Emulator` | Canonical emulator repo (private remote) | `v0.1.0-rc1` (EMU-07) @ `90e5132` |
| `C:\GitHub\DSO2512G-SDK` | Canonical SDK repo (private remote) | `v0.1.0` candidate (pending `FW-REC-01`) |
| `local/checkouts/fw-operator` | Editable operator firmware checkout | `operator/main` @ `9519bd3` |
| `local/checkouts/fw-dev-03-r1-defect05-reference` | Accepted native reference | `d0ab6a5` |
| `local/checkouts/emu-07` | Preferred isolated emulator checkout | `v0.1.0-rc1` @ `90e5132` |
| `local/checkouts/emu-06` | Preserved previous emulator reference | `9b98bf5` |

## 2. Installation & Verification

1. Copy `config/sdk.config.example.json` to `local/sdk.config.json` (gitignored) and set local paths for `stock_body_path` and (optionally) `stock_r8_1_path`.
2. Run:
   ```powershell
   powershell -ExecutionPolicy Bypass -File Setup_Development.ps1 -CheckOnly
   ```
   Requires: xPack ARM GCC `14.2.1-1.1`, xPack Windows Build Tools `4.4.1-3` (GNU Make 4.4.1), Git for Windows POSIX utilities, Python 3.10+, and the existing emulator `.venv` (reused read-only).

## 3. Normal Operator Workflow

1. **Open SDK:** `Launch_Manager.bat` (Tkinter GUI) or `Open_Workspace.bat` (multi-root VS Code).
2. **Select firmware target:** choose `Operator Checkout (editable)` for personal C changes, or a reference checkout (`fw-dev-03-r1-defect05`, `fw-dev-03-r1`, `fw-dev-03`, `fw-dev-02`).
3. **Edit C/C++ source:** modify files inside `local/checkouts/fw-operator/v10_firmware/`.
4. **Compile:** `Build_V10.bat` (Standard), `Build_V10_DIAG.bat` (DIAG), `Clean_Build.bat` (clean), or click `Build` in the GUI manager.
5. **Inspect results:** review console output, `local/artifacts/<build_id>/BUILD_MANIFEST.json`, `build.log`, `.map`, `.symbols.txt`, or run `python scripts\inspect_elf.py`.
6. **Launch in emulator (verified profiles):**
   - Latest build: `Run_Emulator.bat` (or `Build_And_Run.bat` — refuses stale firmware on compile failure)
   - Factory V2.0.5-III: `python scripts\run_emulator.py --profile factory-v205 --gui`
   - Modified-stock R8.1: `python scripts\run_emulator.py --profile stock-r8.1 --gui`
   - Native DEFECT-05 (`d0ab6a5`): `python scripts\run_emulator.py --profile native-defect05 --gui`
   - Future reconstruction candidate: `python scripts\run_emulator.py --profile reconstruction-candidate --gui`
7. **Compare outputs:** run two profiles with `--screenshot local\logs\<name>.ppm` and compare the firmware-generated LCD captures and UART logs.

## 4. Factory Reconstruction Track Readiness (`FW-REC-01`)

`config/launch.profiles.json` includes `factory-v205`, `stock-r8.1`, `native-defect05`, `native-latest`, and a reserved `reconstruction-candidate` slot. No separate reconstruction build architecture is invented — future `FW-REC-01` targets plug directly into existing Makefiles and `--firmware <checkout>` builds while keeping proprietary binaries local and gitignored.

EMU-07's reconstruction tools (`dso_emu.debug.reconstruct`) are available directly from `local/checkouts/emu-07/src` (without duplicating them in the SDK):
```powershell
$env:PYTHONPATH = 'C:\GitHub\DSO2512G-SDK\local\checkouts\emu-07\src'
C:\GitHub\DSO2512G-Emulator\.venv\Scripts\python.exe -c "import dso_emu.debug.reconstruct as r; print(dir(r))"
```

## 5. Error Recovery

- **Build fails:** read `local/artifacts/<failed_build_id>/build.log`, fix the C error, and rebuild. `Build_And_Run.bat` never launches stale firmware.
- **SHA-256 mismatch:** verify `stock_body_path` or profile binary matches the pinned hash in `config/inputs.manifest.json` / `config/launch.profiles.json`.
- **Stale objects:** run `Clean_Build.bat`.
- **Recover SDK source:** restore from `local/sdk-v0.1.0.bundle`.

## 6. Open External Dependencies & Limitations

- **EMU-07 (`v0.1.0-rc1` @ `90e5132`):** integrated into `local/checkouts/emu-07` with INTC/IRQ delivery and `dso_emu.debug.reconstruct`. Limitations: emulation only (not physically qualified), no full-flash programming, and real USB hardware enumeration is out of scope.
- **FW-REC-01:** not yet delivered in `files_dso\development\preservation\`. Definitive SDK `v0.1.0` tag publication remains deferred until `FW-REC-01` integration is complete.
- **Independent-disk backup:** pending operator execution.
