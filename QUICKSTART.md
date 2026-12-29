# DSO2512G Community Developer Tools — Quickstart

> **Developer Preview — Not Physically Validated.**  
> The emulator is a software model of the Allwinner F1C100s (ARM926EJ-S) SoC and board interfaces — **not** a physically calibrated oscilloscope model.  
> The current native firmware (`v10_app`) is an **independent C reconstruction**. Faithful reconstruction of the original factory source begins with `FW-REC-01` (pending).  
> No proprietary factory firmware, flash dumps, stock-derived tables, or prebuilt toolchains are distributed with these repositories.

## 1. Supported Platforms

| Platform | Status |
|---|---|
| **Windows 10/11 (x86-64)** | **Verified** (Python 3.13, xPack ARM GCC 14.2.1-1.1, GNU Make 4.4.1, Git for Windows) |
| **Linux (x86-64)** | **Not yet runtime-qualified** — Python scripts and Makefiles use standard POSIX conventions and are expected to work, but have not been end-to-end verified in this preview |

## 2. Prerequisites (Install Separately)

1. **Git** (on Windows, Git for Windows provides the POSIX utilities required by the firmware Makefiles: `sh`, `mkdir`, `rm`, `tee`, `cmp`, `printf`, `test`, `head`, `grep`, `awk`).
2. **Python 3.10+** (with `tkinter` for the GUI).
3. **xPack GNU Arm Embedded GCC 14.2.1-1.1** (exact reference compiler for deterministic hashes):
   - Download from <https://github.com/xpack-dev-tools/arm-none-eabi-gcc-xpack/releases/tag/v14.2.1-1.1>
   - Windows archive SHA-256: `0b2d496b383ba578182eb57b3f7d35ff510e36eda56257883b902fa07c3bba55`
4. **GNU Make 4.x** (Windows: `xpack-windows-build-tools-4.4.1-3-win32-x64.zip` from <https://github.com/xpack-dev-tools/windows-build-tools-xpack/releases>; SHA-256 `113d4dfdbbc56dc9b865c9f75d38cd0da82f0d7094187e6f7a803fe6eef1d218`).

## 3. Directory Layout (Side-by-Side Recommended)

```text
<workspace>/
├── DSO2512G-Firmware/   # https://github.com/Jduroncortiz/DSO2512G-Firmware (develop @ d0ab6a5)
├── DSO2512G-Emulator/   # https://github.com/Jduroncortiz/DSO2512G-Emulator (main @ v0.1.0-rc2 / 060c908)
└── DSO2512G-SDK/        # https://github.com/Jduroncortiz/DSO2512G-SDK (main)
```

Clone all three side-by-side (ordinary `git clone`, no feature branch flag needed):
```powershell
git clone -b develop https://github.com/Jduroncortiz/DSO2512G-Firmware.git
git clone https://github.com/Jduroncortiz/DSO2512G-Emulator.git
git clone https://github.com/Jduroncortiz/DSO2512G-SDK.git
```

## 4. Install the Emulator Environment (Windows)

```powershell
cd DSO2512G-Emulator
powershell -ExecutionPolicy Bypass -File setup_windows.ps1
.\.venv\Scripts\python.exe -m pytest -v
```

*Dependency license note:* `unicorn==2.1.1` (**GPL-2.0**), `capstone==5.0.3` (BSD-3-Clause), `pyelftools==0.31` (Public Domain), `pytest==9.1.1` (MIT). Note that `unicorn.__version__` prints `2.1.0` at runtime due to an upstream 2.1.1 packaging quirk; `importlib.metadata.version("unicorn")` confirms `2.1.1`.

*(Linux — not yet runtime-qualified):* `bash setup_linux.sh`.

## 5. Initialize the SDK Workspace

On a fresh clone, create the gitignored `local` directory before copying the template config:

```powershell
cd DSO2512G-SDK
New-Item -ItemType Directory -Force -Path local | Out-Null
copy config\sdk.config.example.json local\sdk.config.json
```

Edit `local\sdk.config.json` (gitignored) to point to:
- `firmware_checkout`: `../DSO2512G-Firmware` (`develop` @ `d0ab6a5`)
- `emulator_checkout`: `../DSO2512G-Emulator` (`main` @ `v0.1.0-rc2`)
- `emulator_python`: `../DSO2512G-Emulator/.venv/Scripts/python.exe`
- `xpack_gcc_dir`: extracted `xpack-arm-none-eabi-gcc-14.2.1-1.1` directory
- `build_tools_dir`: extracted `xpack-windows-build-tools-4.4.1-3` directory
- `stock_body_path`: path to **your own legally obtained** V2.0.5-III application body (`648,160 B`, SHA-256 `34ea72acf71454fb8a9170666cfd148e84dbccf53305fc79a118c25b59f6be9a`)

Verify setup **before** running `Build_And_Run.bat`:
```powershell
powershell -ExecutionPolicy Bypass -File Setup_Development.ps1 -CheckOnly
```

## 6. Firmware Compatibility Matrix

| Profile / Target | Format | Expected Size | Expected SHA-256 | Notes |
|---|---|---:|---|---|
| `factory-v205` | Raw body @ `0x80000000` (no 0x20 header) | `648,160 B` | `34ea72ac...6be9a` | Supply your own legally obtained stock body; required to generate build-time tables |
| `stock-r8.1` | App image (header + body) | `658,592 B` | `033aa815...c9c` | Modified-stock extension; generated locally via `fwpatch.py` |
| `native-defect05` | Flat ARM binary @ `0x80000000` | `117,456 B` | `c7b2f30f...264` | Compiled from `DSO2512G-Firmware` `develop` (`d0ab6a5`) |
| `reconstruction-candidate` | Flat ARM binary / ELF | TBD | TBD | Reserved for `FW-REC-01` (pending) |

## 7. Build & Run Examples (Windows Verified)

```powershell
# Compile Standard or DIAG native firmware
.\Build_V10.bat
.\Build_V10_DIAG.bat
.\Clean_Build.bat

# Build and launch GUI (refuses to launch stale firmware if compilation fails)
.\Build_And_Run.bat

# Launch GUI via verified profile
python scripts\run_emulator.py --profile native-defect05 --gui
python scripts\run_emulator.py --profile factory-v205 --gui

# Or launch factory V2.0.5-III directly via Emulator batch file:
#   Without NOR image (uses blank 0xFF flash):
..\DSO2512G-Emulator\Launch_Factory_V205.bat "<path-to-stock-body.bin>"
#   With user-supplied 4 MiB SPI0 NOR image:
..\DSO2512G-Emulator\Launch_Factory_V205.bat "<path-to-stock-body.bin>" "<path-to-nor-4MiB.bin>"

# Headless run with virtual signal, screenshot, and trace export
python scripts\run_emulator.py --profile native-defect05 --signal sine --max-insns 4000000 --screenshot local\logs\screen.ppm --trace-txt local\logs\trace.txt

# Open multi-root VS Code workspace or Tkinter SDK Manager
.\Open_Workspace.bat
.\Launch_Manager.bat
```

## 8. Emulator GUI, Front Panel & Debugging

- **Virtual Front Panel:** Buttons `K02`–`K17` (including `K15` RUN/STOP and `K02` MENU), `PE11 (PWR/Mod)`, and `Virtual Reset`, wired to the emulated GPIO shift-chain.
- **Signals:** `--signal sine` (default) or `--signal dc`; live CH1/CH2 controls in the GUI Instrument View.
- **ELF inspection:** `python scripts\inspect_elf.py --size` or `--grep app_view`.
- **Reconstruction utilities (EMU-07):** import `dso_emu.debug.reconstruct` with `PYTHONPATH=<emulator>/src`.
- **Breakpoints & traces:** `--breakpoint 0x80001000`, `--trace-level full|uart-only|off`, `--trace-json`, `--trace-txt`, `--disasm`.

## 9. Troubleshooting

- **`arm-none-eabi-gcc not found`:** check `xpack_gcc_dir` in `local\sdk.config.json` and re-run `Setup_Development.ps1 -CheckOnly`.
- **Stock body SHA-256 mismatch:** verify you supplied the 648,160-byte application *body* (without the 0x20-byte image header).
- **`Launch_Factory_V205.bat` reports no stock binary configured:** pass `"<path-to-stock-body.bin>"` (and optionally `"<4MiB-nor.bin>"`) as arguments, or set `STOCK_BIN` (and optionally `NOR_BIN`) in `local\paths.bat` (gitignored).
- **Stale object errors:** run `.\Clean_Build.bat`.

## 10. Known Limitations

- Emulation only — not physically validated, not calibrated, no physical hardware/flash operations.
- No real USB hardware enumeration (loopback TCP bridge only on `127.0.0.1:15120` in INT-01+ revisions).
- Linux installation and execution are not yet runtime-qualified.
- Definitive SDK `v0.1.0` release remains pending `FW-REC-01`.
