# Build Environment Audit — DSO2512G-SDK-01

## 1. Firmware Build System Requirements

Inspected repositories:
- `C:\GitHub\DSO2512G-Firmware` (`develop` @ `9deb0b6`, branch `v10-r25-r1` @ `71749f3`)
- `FW-DEV-02` cumulative bundle (`4ca66554f27b5f1d18714444e6fc3da88edf7b1b`, base `591746c9cf0dbb9033dec453825698b6d98a0301`)

Requirements from `toolchain.mk`, `BUILD_INSTRUCTIONS.md`, and `v10_firmware/Makefile`:
- **Cross-compiler**: **xPack GNU Arm Embedded GCC 14.2.1-1.1** (`arm-none-eabi-gcc 14.2.1 20241119`).
  - Flags: `-mcpu=arm926ej-s -marm -mfloat-abi=soft -ffreestanding -fno-builtin -fno-common -ffunction-sections -fdata-sections -fno-stack-protector -fstack-usage -Os -Wall -Wextra -Werror`.
  - `v10_app` links `libgcc` via `$(shell $(CC) -mcpu=arm926ej-s -marm -mfloat-abi=soft -print-libgcc-file-name)`.
  - `FW-DEV-02` additionally enables `-MMD -MP` header dependency tracking and a `.build_flags` sentinel so switching between Standard and `-DV10_DIAG` automatically triggers a rebuild.
- **GNU Make**: 4.x (provided locally via `xpack-windows-build-tools-4.4.1-3-win32-x64.zip`).
- **POSIX shell utilities** (used by Makefile recipes): `sh`, `mkdir`, `rm`, `tee`, `cmp`, `printf`, `test`, `head`, `grep`, `awk`. Already present in Git for Windows (`C:\Program Files\Git\usr\bin`) — no WSL or MSYS2 package installation required!
- **Python 3**: Called as `python3` by the Makefile rules for stock-derived table extraction. On Windows, the SDK creates a local-only shim at `local/shims/python3.cmd` prepended to `PATH` only inside the build subprocess (no global `PATH` changes).
- **Linker script**: `v10_firmware/targets/v10_app/v10_app.ld` (`ENTRY(_start)`, `RAM` at `0x80000000`, length `0x40000` = 256 KiB; `.data` must be empty; 16 KiB aligned `.ttb`; 4 KiB SVC stack + exception stacks).

## 2. Stock-Derived Local Inputs

Complete native `v10_app` builds require the operator's pinned V2.0.5-III stock application body:
- Expected size: `648,160` bytes (image minus 0x20-byte header)
- Expected SHA-256: `34ea72acf71454fb8a9170666cfd148e84dbccf53305fc79a118c25b59f6be9a`
- Local authorized source located (never moved or modified):
  `C:\Projects\2026_06_Home_lab_electronics\data\native-tests\files_dso\development\preservation\SNAPSHOT_20261222T140846\stock_authoritative\DSO2512G_stock_v2.0.5-III_body.bin`

Extracted build-time C tables (generated locally into gitignored paths, never distributed):
1. `stock_derived/generated/lcd_init_seq.c` (`tools/extract_lcd_init.py`) — **required**
2. `stock_derived/generated/interp_tab_b.c` (`tools/extract_interp_tab.py`) — fast-timebase sinc table B
3. `stock_derived/generated/gen_rom_table.c` (`tools/extract_gen_rom.py`) — generator ROM wave table type 6

Each extractor independently verifies the SHA-256 of the stock body and refuses mismatched inputs. The SDK verifies the SHA-256 prior to invoking the extractors as well.

## 3. Native Windows Build Compatibility

**Result: YES — complete native Windows builds work without WSL or Docker**, using:
- Project-local `xpack-arm-none-eabi-gcc-14.2.1-1.1` (win32-x64)
- Project-local `xpack-windows-build-tools-4.4.1-3` (`make.exe`)
- Existing Git for Windows `usr/bin` POSIX utilities
- Local `python3.cmd` shim pointing to the existing Windows Python interpreter

Key Windows adaptation handled cleanly by `scripts/build_firmware.py`:
- Passing an absolute Windows path with a drive letter (e.g. `C:/...`) into `LCD_INIT_SEQ` breaks `$(patsubst %.c,$(OUT)/%.o,...)` because `:` is illegal in Windows filenames. Instead, the SDK copies the verified generated `.c` files into the isolated checkout's gitignored `v10_firmware/stock_derived/generated/` folder and passes forward-slash paths for `OUT`, `XPACK_DIR`, and `STOCK_BODY`.
