# DSO2512G-SDK Operator Development Guide

## 1. Initial Setup

1. Ensure `local/sdk.config.json` exists (copied from `config/sdk.config.example.json` if running on a new machine).
2. Run the idempotent setup script:
   ```powershell
   powershell -ExecutionPolicy Bypass -File Setup_Development.ps1 -CheckOnly
   ```
   To configure your authorized stock application body path:
   ```powershell
   powershell -ExecutionPolicy Bypass -File Setup_Development.ps1 -StockBody "C:\path\to\DSO2512G_stock_v2.0.5-III_body.bin"
   ```
3. All local paths, toolchains, checkouts, generated tables, and artifacts live under `local/` (gitignored).

## 2. Opening the VS Code Workspace

Double-click `Open_Workspace.bat` or run:
```powershell
code vscode\DSO2512G.code-workspace
```
The multi-root workspace includes:
- `DSO2512G-SDK` (scripts, docs, config)
- `Firmware (Isolated SDK Checkout)` (safe local copy to read and edit C code)
- `Emulator (Frozen EMU-03 Checkout)` (read-only reference checkout)

Recommended extensions are listed in `vscode/extensions.json` (`ms-vscode.cpptools`, `ms-python.python`, `ms-vscode.makefile-tools`). They are not installed automatically.

## 3. Firmware Source Organization

Inside `<firmware-checkout>/v10_firmware/`:
- `targets/v10_app/` — Application entry (`start.S`, `main.c`), core state machine (`app.c`), display (`app_view.c`), generator (`app_gen.c`), USB handler (`app_usb.c`), linker script (`v10_app.ld`).
- `shared_f1c100s/include/` — Shared C headers.
- `shared_f1c100s/src/` — Drivers and instrument logic (PIO, SPI, UART, timer, LCD, FPGA, acquisition, trigger, waveform, measurements, cursors, USB CDC).
- `boards/v10_pcb1011/` — Board-specific LCD, panel, and FPGA glue.
- `tools/` — Stock-derived table extractors and static audit scripts.

## 4. Reading, Modifying, and Adding C Sources / Headers

- **Modify an existing C function**: Edit the file inside your isolated checkout (e.g., `local/checkouts/fw-dev-02/v10_firmware/targets/v10_app/app_view.c`).
- **Add a new C source file**:
  1. Place `my_mod.c` under `v10_firmware/shared_f1c100s/src/` (or `targets/v10_app/`).
  2. Add it to `APP_SRCS` in `v10_firmware/Makefile`.
- **Add a new header**: Place `my_mod.h` in `v10_firmware/shared_f1c100s/include/` and `#include "my_mod.h"`.
- Compilation uses `-Wall -Wextra -Werror`, so warnings fail the build immediately.

## 5. Compiling Standard and DIAG Firmware

- Standard build (incremental): `Build_V10.bat`
- Diagnostic build (`-DV10_DIAG`, verbose UART2 trace): `Build_V10_DIAG.bat`
- Clean Standard rebuild: `Clean_Build.bat`
- Build a specific checkout:
  ```powershell
  python scripts\build_firmware.py --firmware C:\path\to\checkout --variant standard
  ```
- Every build prints duration, commit/dirty status, BIN/ELF sizes, SHA-256 hashes, and artifact path.

## 6. Running the Emulator & Selecting Historical Versions

- Build and launch (refuses to launch stale firmware if build fails): `Build_And_Run.bat`
- Launch latest Standard build in GUI: `Run_Emulator.bat`
- Launch latest DIAG build in GUI: `python scripts\run_emulator.py --variant diag --gui`
- Launch a specific binary or historical reference:
  ```powershell
  python scripts\run_emulator.py C:\path\to\v10_app.bin --signal sine --max-insns 2000000
  ```
- Headless capture with screenshot and log export:
  ```powershell
  python scripts\run_emulator.py --variant standard --signal sine --max-insns 5000000 --screenshot local\logs\screen.ppm
  ```

## 7. Understanding Compiler Errors & Inspecting Symbols

- VS Code tasks include the `$gcc` problem matcher, so errors appear directly in the Problems panel.
- Full compiler output is saved in `local/artifacts/<build_id>/build.log`.
- Inspect section sizes:
  ```powershell
  python scripts\inspect_elf.py --size
  ```
- Search symbols:
  ```powershell
  python scripts\inspect_elf.py --grep app_view
  ```
- Map an address to C function and line:
  ```powershell
  python scripts\inspect_elf.py --addr 0x80000100
  ```

## 8. Locating Build Artifacts

Each successful build creates `local/artifacts/build_<timestamp>_<variant>_<commit>_<clean|dirty>/`:
- `v10_app.bin` — Flat binary loaded at `0x80000000`
- `v10_app.elf` — ELF32 ARM image with symbols
- `v10_app.map` — Linker memory map
- `v10_app.symbols.txt` — Sorted `nm -n` symbol table
- `v10_app.dis` — Disassembly
- `build.log` — Complete compiler/linker output
- `SHA256SUMS` — Binary and ELF SHA-256 digests
- `BUILD_MANIFEST.json` — Commit, dirty flag, toolchain version, input hashes, entry point, memory layout, sizes, hashes
- `compile_commands.json` — Captured GCC commands for IntelliSense

Modified working trees are always tagged `_dirty` in both the build ID and `BUILD_MANIFEST.json`. Named builds under `local/artifacts/published/` are never auto-pruned.

## 9. Branching, Updating, and Recovering

- **Create a personal branch** (inside your isolated checkout):
  ```powershell
  git -C local\checkouts\fw-dev-02 checkout -b my-experiment
  ```
- **Preserve local changes**: Never run `git reset --hard` unless intentional; the SDK never stashes, resets, or overwrites your source edits.
- **Update from upstream develop**:
  ```powershell
  git -C local\checkouts\fw-dev-02 fetch origin develop
  git -C local\checkouts\fw-dev-02 merge origin/develop
  ```
- **Recover from a failed build**: Inspect `local/artifacts/<failed_build_id>/build.log`, fix the C error, and re-run `Build_V10.bat`. Run `Clean_Build.bat` if object state appears stale.
