# Future USB & Debugging Integration Points

This document defines the extension points reserved in `config/sdk.config.example.json` for upcoming EMU-04 and FW-DEV-03 capabilities. SDK-01 does **not** implement virtual MUSB hardware or a GDB stub.

## 1. Virtual USB CDC Transport (EMU-04)

Reserved config block in `local/sdk.config.json`:
```json
"future_integration": {
  "usb_transport": {
    "enabled": false,
    "type": "tcp",
    "host": "127.0.0.1",
    "port": 0,
    "protocol": "dso-v10-native-cdc"
  }
}
```

Expected integration points:
- **Emulator USB command console**: Launch flag (e.g., `--usb-tcp 127.0.0.1:<port>`) exposing the virtual MUSB CDC endpoint over localhost TCP.
- **Firmware status queries**: Commands such as `#STAT` / `#INFO` / `#CAPS` routed from SDK CLI or GUI to the TCP transport.
- **Measurement retrieval**: `#MEASX` / `#MEAS` readout parsing into JSON/CSV for automated test runs.
- **Waveform export**: Capture buffer download (`#SNAP` / `#WF`) saved into `local/logs/`.
- **Dedicated PC application**: The same TCP endpoint can be consumed directly by a standalone PC client without modifying firmware builds.

## 2. Source-Level Debugging (Future)

Reserved config block:
```json
"gdb_server": {
  "enabled": false,
  "host": "127.0.0.1",
  "port": 3333
}
```

Currently supported debugging in SDK-01:
- ARM binutils symbol listing and address-to-line lookup via `scripts/inspect_elf.py` (`arm-none-eabi-nm`, `arm-none-eabi-addr2line`, `arm-none-eabi-size`).
- Emulator execution tracing (`--trace-json`, `--trace-txt`, `--disasm`), breakpoints (`--breakpoint <addr>`), and LCD framebuffer PPM screenshots (`--screenshot`).

Full source-level GDB debugging is **not** claimed until the emulator exposes a GDB Remote Serial Protocol (RSP) stub.
