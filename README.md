# DSO2512G-SDK

Independent local development environment integrating the native C firmware (`DSO2512G-Firmware`) with the ARM926EJ-S emulator (`DSO2512G-Emulator`) — without modifying active development branches or distributing proprietary binaries.

## Quick Start

1. Verify environment and toolchain:
   ```powershell
   powershell -ExecutionPolicy Bypass -File Setup_Development.ps1 -CheckOnly
   ```
2. Build native V10 firmware:
   - Standard: `Build_V10.bat`
   - Diagnostic (`-DV10_DIAG`): `Build_V10_DIAG.bat`
   - Clean Standard: `Clean_Build.bat`
3. Build and launch in emulator:
   - `Build_And_Run.bat` (never launches stale firmware if compilation fails)
4. Launch emulator alone:
   - `Run_Emulator.bat`
5. Open multi-root VS Code workspace:
   - `Open_Workspace.bat`
6. Open lightweight graphical manager (Tkinter):
   - `Launch_Manager.bat`

## Documentation

- [Community Quickstart (Portable Setup)](QUICKSTART.md)
- [Operator Development Guide](docs/OPERATOR_GUIDE.md)
- [Third-Party Notices & Licenses](THIRD_PARTY_NOTICES.md)
- [Hands-On First Modification Tutorial](docs/TUTORIAL_FIRST_MOD.md)
- [Build Environment Audit](docs/BUILD_AUDIT.md)
- [Future USB & Debugging Integration Points](docs/FUTURE_INTEGRATION.md)
- [SDK-01 Technical Handoff Report](docs/SDK01_HANDOFF_REPORT.md)

## Safety & Isolation

- `local/` is completely gitignored (local paths, toolchains, isolated checkouts, generated stock-derived C tables, build artifacts, logs).
- No proprietary firmware, flash dumps, or stock-derived tables are committed to this repository.
- No hardcoded Windows username; use `config/sdk.config.example.json` as the template for `local/sdk.config.json`.
- Always use isolated checkouts under `local/checkouts/` so concurrent assignments (`FW-DEV-03`, `EMU-04`) are never disturbed.
