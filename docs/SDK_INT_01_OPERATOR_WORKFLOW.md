# SDK-INT-01 — Integrated Operator Workflow

## 1. Edit Personal C Source

Edit firmware C files inside your dedicated operator checkout (never edit reference checkouts):

- **Editable operator checkout:** `local/checkouts/fw-operator` (branch `operator/main`, based on FW-DEV-03 `9519bd34a1fb32dd1e523419b0d5283b7499b1c1`)
- **Preserved references:** `local/checkouts/fw-dev-03`, `local/checkouts/fw-dev-02`, and frozen `r25-r1`
- Open the multi-root workspace with `Open_Workspace.bat` (opens `vscode/DSO2512G.code-workspace` with `fw-operator` first).

## 2. Compile Firmware

- **Standard build:** `Build_V10.bat` (or `Build` in `Launch_Manager.bat`)
- **DIAG build (`-DV10_DIAG`):** `Build_V10_DIAG.bat`
- **Clean build:** `Clean_Build.bat`
- **Build & launch:** `Build_And_Run.bat` (never launches stale firmware if compilation fails)
- Artifacts (BIN, ELF, MAP, symbols, logs, `SHA256SUMS`, `BUILD_MANIFEST.json`, `compile_commands.json`) are saved under `local/artifacts/build_<timestamp>_<variant>_<commit>_<clean|dirty>/`.

## 3. Select an Emulator Revision

Configured in `config/emulator.revisions.json`:

| ID | Tag | Commit | Path |
|---|---|---|---|
| `int-01` (default) | `int-01-checkpoint` | `ef6133f` | `local/checkouts/emu-int-01` |
| `emu-03` (reference) | `emu-03-checkpoint` | `828ac85` | `local/checkouts/emu-03` |

Switch per run with `--emulator-dir`:
```powershell
python scripts\run_emulator.py --variant standard --emulator-dir local\checkouts\emu-03 --gui
```
Or permanently in `local/sdk.config.json` (`"emulator_checkout"`).

## 4. Launch the Native LCD Emulator

- GUI (Instrument View + Debugger + virtual front panel including K15 RUN/STOP + USB Console):
  ```powershell
  .\Run_Emulator.bat
  ```
- Headless capture with screenshot and log:
  ```powershell
  python scripts\run_emulator.py --variant standard --signal sine --max-insns 12000000 --trace-level uart-only --permissive-mmio --screenshot local\logs\screen.ppm
  ```

## 5. Access Virtual USB (Loopback TCP Bridge)

When running `int-01-checkpoint` (`ef6133f`), the loopback TCP USB bridge binds strictly to `127.0.0.1:15120` (ASCII line protocol, serialized over `VirtualUsbHost` -> `UsbMusbPeripheral` -> firmware):
```powershell
C:\GitHub\DSO2512G-Emulator\.venv\Scripts\python.exe local\checkouts\emu-int-01\examples\usb_client_demo.py --host 127.0.0.1 --port 15120
```

## 6. Preserve Personal Modifications & FW-DEV-03-R1 Plan

- Always commit or keep personal edits on `operator/main` inside `local/checkouts/fw-operator`.
- The SDK never stashes, resets, or overwrites your source changes.
- When Claude delivers the accepted **FW-DEV-03-R1** bundle:
  1. Import into a **separate** checkout `local/checkouts/fw-dev-03-r1` (never overwrite `fw-dev-03` or `fw-operator`).
  2. Compile clean Standard and DIAG targets via `scripts/build_firmware.py --firmware local/checkouts/fw-dev-03-r1 --clean --publish fw-dev-03-r1`.
  3. Record BIN/ELF SHA-256 hashes, stack/linker constraints, MAP, symbols, logs, and manifests under `local/artifacts/published/fw-dev-03-r1/`.
  4. Merge into `fw-operator` only when you explicitly choose to do so.

## 7. Unicorn Dependency Note

`requirements.txt` pins `unicorn==2.1.1` and `importlib.metadata.version("unicorn")` confirms **`2.1.1`** is installed in the shared emulator `.venv` (`capstone==5.0.3`, `pyelftools==0.31`, `pytest==9.1.1`). Runtime `unicorn.__version__` prints `2.1.0` due to an upstream Unicorn 2.1.1 packaging quirk. No environment changes were made.
