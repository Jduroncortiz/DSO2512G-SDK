# SDK-01 Technical Handoff Report

**Status:** SDK-01 Technical Review Gate — Ready for Operator Review  
**Date:** 2026-12-27  
**SDK Repository:** `C:\GitHub\DSO2512G-SDK` (independent local Git repo, no remote)

## 1. Deliverables Summary

1. **Working local SDK repository** with clean `.gitignore` (excludes `local/`, binaries, ELF/MAP/DIS, stock-derived `.c` tables, bundles, archives).
2. **Verified toolchain setup** (`Setup_Development.ps1`):
   - `xpack-arm-none-eabi-gcc-14.2.1-1.1` (win32-x64, archive SHA-256 `0b2d496b383ba578182eb57b3f7d35ff510e36eda56257883b902fa07c3bba55`)
   - `xpack-windows-build-tools-4.4.1-3` (GNU Make 4.4.1, archive SHA-256 `113d4dfdbbc56dc9b865c9f75d38cd0da82f0d7094187e6f7a803fe6eef1d218`)
   - Existing Git for Windows POSIX tools (`C:/Program Files/Git/usr/bin`)
   - Existing Emulator venv (read-only; `unicorn=2.1.0`, `capstone=5.0.3`, `tk=8.6`)
   - Free disk space remaining on `C:\`: ~5.0 GB (archives deleted after extraction)
3. **Complete native Windows firmware builds** (no WSL or Docker required) with `Build_V10.bat`, `Build_V10_DIAG.bat`, `Clean_Build.bat`, `Build_And_Run.bat`, `Run_Emulator.bat`, `Open_Workspace.bat`, `Launch_Manager.bat`.
4. **Build artifact and manifest management** (`scripts/build_firmware.py`): unique build IDs, `BUILD_MANIFEST.json`, `SHA256SUMS`, `.map`, `.symbols.txt`, `.dis`, `build.log`, `compile_commands.json`, dirty-tree flagging, configurable retention, named `published/` folder never auto-pruned.
5. **Emulator integration** (`scripts/run_emulator.py`): frozen EMU-03 reference checkout (`local/checkouts/emu-03` @ `828ac85`), read-only use of existing `.venv`, SHA-256 verification before launch, log/trace/screenshot export.
6. **VS Code multi-root workspace** (`vscode/DSO2512G.code-workspace`) and **extensions.json**.
7. **Lightweight Tkinter graphical development manager** (`scripts/sdk_gui.py`, `Launch_Manager.bat`).
8. **Operator documentation & hands-on tutorial** (`docs/OPERATOR_GUIDE.md`, `docs/TUTORIAL_FIRST_MOD.md`, `docs/BUILD_AUDIT.md`, `docs/FUTURE_INTEGRATION.md`).
9. **Verification suite** (`tests/verify_sdk.py`): **9 passed, 0 failed**.

## 2. Immediate FW-DEV-02 Artifact Handoff (for EMU-04)

Imported `fw-dev-02.bundle` (SHA-256 `1af7af1353e048c5b46c61fda9427c6d1f6a99e23a4b619707c1bf475dc9205e`) into isolated checkout `local/checkouts/fw-dev-02` at commit `4ca66554f27b5f1d18714444e6fc3da88edf7b1b` (base `591746c9cf0dbb9033dec453825698b6d98a0301`).

Both builds matched Claude's `HASHES.txt` **byte-for-byte**:

| Variant | Size (B) | Expected SHA-256 (`HASHES.txt`) | Built SHA-256 (Windows xPack 14.2.1-1.1) | Match |
|---|---:|---|---|---|
| Standard (`v10_app.bin`) | 104,536 | `b08f48c716fe59732ef829754f61882998900c44f297ccd051cd5330c15b0b8e` | `b08f48c716fe59732ef829754f61882998900c44f297ccd051cd5330c15b0b8e` | **EXACT** |
| DIAG (`v10_app_DIAG.bin`) | 104,824 | `25640a35e9374d99427170bb1fcaf9f6d17da76932306bfd762e3ceb0bef2b08` | `25640a35e9374d99427170bb1fcaf9f6d17da76932306bfd762e3ceb0bef2b08` | **EXACT** |

Published artifact directory:
`C:\GitHub\DSO2512G-SDK\local\artifacts\published\fw-dev-02\`
- `v10_app.bin` (`104,536 B`, `b08f48c716fe59732ef829754f61882998900c44f297ccd051cd5330c15b0b8e`)
- `v10_app.elf` (`148,968 B`, `d4aa72664db662018ba7d56cfcab845c7abc99a64efe6e993d458ec9fe5cb785`)
- `BUILD_MANIFEST.json`
- `v10_app_DIAG.bin` (`104,824 B`, `25640a35e9374d99427170bb1fcaf9f6d17da76932306bfd762e3ceb0bef2b08`)
- `v10_app_DIAG.elf` (`149,412 B`, `c2b9dc9fcbdeb9405075879757c3a57b35c8c06a79fd91d050421857f29394c1`)
- `BUILD_MANIFEST_DIAG.json`

## 3. Build-to-Emulator & Source Modification Demonstration

### A. FW-DEV-02 Standard in frozen EMU-03 (`828ac85`, 12M insns, sine input)
- Perf: `37.4 s`, `320,877 insns/s`
- Reached `FPGA LINK OK`, `USB CDC READY (UNVALIDATED)`, `MS LOOP`, `MS ACQ_READY`
- LCD: `cmds=484`, `data=320,522`, `pixels=159,616`, `non_black=7,390`, `frames=153`, `disp_on=True`
- Evidence: `local/logs/fw_dev_02_ui.log`, `local/logs/fw_dev_02_ui.ppm`

### B. Source modification cycle in disposable checkout (`local/checkouts/fw-demo-mod`)
- Unmodified baseline: `build_20261227T132742Z_standard_4ca66554f27b_clean` (`dirty=False`), SHA-256 `b08f48c716fe59732ef829754f61882998900c44f297ccd051cd5330c15b0b8e`
- Modified `v10_firmware/targets/v10_app/main.c` line 112 banner to `DSO2512G V10 NATIVE R25 [SDK-01 MOD DEMO]`
- Rebuilt: `build_20261227T132928Z_standard_4ca66554f27b_dirty` (`dirty=True`), SHA-256 `5f17e222169fa880f358d69b8e58066dbb93e7b1db87f03633f8a7980551d06b`
- Executed in frozen EMU-03: actual UART output printed `DSO2512G V10 NATIVE R25 [SDK-01 MOD DEMO]`
- Disposable checkout reverted cleanly afterward (`git status` empty).
- Evidence preserved in `local/logs/demo_mod/` (`demo_mod.diff`, `demo_build_manifest.json`, `demo_emu.log`).

## 4. Concurrent Boundary Verification

- `C:\GitHub\DSO2512G-Firmware` was **not modified** (only read-only inspection).
- `C:\GitHub\DSO2512G-Emulator` active branch (`feature/emu-04-interactive-and-usb`) and `.venv` were **not modified** (`.venv` used read-only).
- Frozen `R8.1` and `R25-R1` checkpoints and `files_dso` research directory were **not modified**.

## 5. Minimal Integration Requests for Claude (FW-DEV-03) and Antigravity (EMU-04)

- **For Antigravity (EMU-04)**:
  1. Keep CLI flags backwards-compatible with EMU-03 (`--board`, `--signal`, `--max-insns`, `--trace-level`, `--permissive-mmio`, `--sha256`, `--screenshot`, `--gui`).
  2. When ready, expose a documented localhost TCP flag (e.g. `--usb-tcp 127.0.0.1:<port>`) for virtual MUSB CDC console integration in the SDK.
  3. Optional future: expose a minimal GDB RSP stub flag for source-level debugging.
- **For Claude (FW-DEV-03)**:
  1. Continue keeping `LCD_INIT_SEQ`, `INTERP_TAB`, and `GEN_ROM` relative to `v10_firmware/` and gitignored under `stock_derived/generated/`.
  2. Continue noting whether a revision adds new stock-derived extractors or changes `STOCK_BODY` SHA-256 so `config/inputs.manifest.json` can be updated cleanly.
  3. Note: the current `v10_firmware/Makefile` links without `-g` (so `addr2line` resolves symbol names like `_start` but reports `??:?`); adding an optional `DEBUG_CFLAGS=-g` target or flag would enable line-level lookup in `inspect_elf.py`.
