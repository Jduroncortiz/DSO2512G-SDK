# Third-Party Notices & Dependency Licenses

`DSO2512G-SDK` itself contains only original orchestration scripts, templates, and documentation (licensed under [MIT](LICENSE)). It does **not** redistribute any external toolchains, Python wheels, or proprietary firmware binaries.

When installed by the developer, the following external components are used:

| Component | Version (Reference) | License | Role |
|---|---|---|---|
| `xPack GNU Arm Embedded GCC` | `14.2.1-1.1` | GPL-3.0 (with GCC Runtime Library Exception) + component licenses | Cross-compiler & ARM binutils (downloaded separately by user) |
| `xPack Windows Build Tools` | `4.4.1-3` | GPL-3.0 (GNU Make) + component licenses | GNU Make for Windows (downloaded separately by user) |
| `Git for Windows` | System install | GPL-2.0 (Git) + MSYS2 component licenses | Source control & POSIX shell utilities |
| `Python` | `3.10+` | PSF License | Script runner & Tkinter GUI |
| `unicorn` (via Emulator) | `2.1.1` | **GPL-2.0** | ARM926EJ-S CPU emulation engine |
| `capstone` (via Emulator) | `5.0.3` | BSD-3-Clause | Disassembly support |
| `pyelftools` (via Emulator) | `0.31` | Public Domain / Unlicense | ELF32-ARM loader |
| `pytest` (via Emulator, dev) | `9.1.1` | MIT | Automated test suite |

## GPL-2.0 Compatibility Note (`unicorn`)

- Both `DSO2512G-SDK` and `DSO2512G-Emulator` license their **original source code** under the **MIT License**, which is one-way compatible with **GPL-2.0** (MIT-licensed code may be combined with GPL-2.0 code).
- Running the emulator loads `unicorn` (**GPL-2.0**) in-process.
- Source-only distribution of the MIT repositories keeps third-party code cleanly separated, **but does not automatically waive GPL-2.0 obligations if you later distribute a combined binary bundle or installer that includes Unicorn**. Any downstream combined binary distribution must comply with GPL-2.0 (including license notices and corresponding source availability for GPL-2.0 components).

## Proprietary / Stock-Derived Inputs

- No DSO2512G factory firmware, flash dumps, calibration records, or stock-derived C tables (`lcd_init_seq.c`, `interp_tab_b.c`, `gen_rom_table.c`) are distributed with this repository.
- Users must supply their own legally obtained compatible V2.0.5-III application body locally.
