# SDK-INT-01 — Integrated Operator Workflow (Maintenance Baseline)

## 1. Active Workspace Revisions

| Role | Path | Branch / Tag | Commit |
|---|---|---|---|
| **Operator firmware (editable)** | `local/checkouts/fw-operator` | `operator/main` | `9519bd34a1fb32dd1e523419b0d5283b7499b1c1` |
| **Preferred candidate (DEFECT-05)** | `local/checkouts/fw-dev-03-r1-defect05-reference` | `feature/fw-dev-03-r1-defect05` | `d0ab6a5ae111a8479d5b6990d8a37947b459f6c7` |
| **FW-DEV-03-R1 reference** | `local/checkouts/fw-dev-03-r1-reference` | `feature/fw-dev-03-r1-integration-fixes` | `2ef22a2d26aed9c70c78d5d8ff7f665238c6aec9` |
| **FW-DEV-03 reference** | `local/checkouts/fw-dev-03` | `feature/fw-dev-03-dsp-and-retained-captures` | `9519bd34a1fb32dd1e523419b0d5283b7499b1c1` |
| **FW-DEV-02 reference** | `local/checkouts/fw-dev-02` | `feature/fw-dev-02-navigation-and-measurements` | `4ca66554f27b5f1d18714444e6fc3da88edf7b1b` |
| **Emulator (preferred default)** | `local/checkouts/emu-int-01-cumulative-final` | `int-01-cumulative-final` | `0d0634240f298a63aab1221854bb8e3d0fec0bfd` |
| **Emulator (previous R1)** | `local/checkouts/emu-int-01-r1` | `int-01-r1-checkpoint` | `418387faab56a466306307113e90d4a32155f521` |
| **Emulator (previous final)** | `local/checkouts/emu-int-01-final` | `int-01-final-checkpoint` | `44be9466434afd5b2358d8a3579bb43262a58a7e` |
| **Emulator (previous INT-01)** | `local/checkouts/emu-int-01` | `int-01-checkpoint` | `ef6133f54dd6bbd1ba24ce77f0e22f988e35ab96` |
| **Emulator (EMU-03 reference)** | `local/checkouts/emu-03` | `emu-03-checkpoint` | `828ac85fa677877802ed8052a21e91b2ca061ed1` |

## 2. Published Firmware Artifacts (`local/artifacts/published/`)

| Directory | Variant | Size (B) | SHA-256 |
|---|---|---:|---|
| `fw-dev-03-r1-defect05` | Standard `v10_app.bin` | `117,456` | `c7b2f30f07db2781157dce573e17eef23d367eb7b11ee9abf521a78679544264` |
| `fw-dev-03-r1-defect05` | DIAG `v10_app_DIAG.bin` | `117,728` | `0b121887009ddfd39ba71c3ba091b5657efc3f0ac40d88af614ab3cd71df871a` |
| `fw-dev-03-r1` | Standard `v10_app.bin` | `117,332` | `6ee5c710b1a9534b043f4208439e537c83aee3b0c91dd962525e1feb5f58fced` |
| `fw-dev-03-r1` | DIAG `v10_app_DIAG.bin` | `117,604` | `b4511dfbf9e33bbbdb0c16800c3eb251bffdfe1839f2de51aacf83a04d9ce09a` |
| `fw-dev-03` | Standard `v10_app.bin` | `116,812` | `373f5c86ad515cf3cc19139a1fa926d9d950de6280bf2a67d5da5c48ca0d8409` |
| `fw-dev-02` | Standard `v10_app.bin` | `104,536` | `b08f48c716fe59732ef829754f61882998900c44f297ccd051cd5330c15b0b8e` |

## 3. Daily Operator Workflow

1. **Edit personal C source:** run `Open_Workspace.bat` and edit inside `local/checkouts/fw-operator/v10_firmware/`.
2. **Compile:** run `Build_V10.bat`, `Build_V10_DIAG.bat`, `Clean_Build.bat`, or use `Launch_Manager.bat` (Tkinter GUI).
3. **Run in emulator:** run `Run_Emulator.bat` or `Build_And_Run.bat` (never launches stale firmware on build failure).
4. **Access virtual USB (loopback TCP):** `127.0.0.1:15120` using `local\checkouts\emu-int-01-cumulative-final\examples\usb_client_demo.py --host 127.0.0.1 --port 15120`.
5. **Switch emulator revision:** pass `--emulator-dir local\checkouts\<name>` to `scripts/run_emulator.py` or update `"emulator_checkout"` in `local/sdk.config.json`.

## 4. Optional Operator-Controlled Upgrade to `d0ab6a5` (Preserves Personal Edits)

`operator/main` is **never** moved automatically. To upgrade when ready:

```powershell
# 1. Verify and commit any personal work in fw-operator first
git -C local\checkouts\fw-operator status
git -C local\checkouts\fw-operator checkout -b backup/before-defect05

# 2. Switch back to operator/main and create a safety tag
git -C local\checkouts\fw-operator checkout operator/main
git -C local\checkouts\fw-operator tag operator-pre-defect05

# 3. Fetch the immutable DEFECT-05 reference commit and merge
git -C local\checkouts\fw-operator fetch ..\fw-dev-03-r1-defect05-reference feature/fw-dev-03-r1-defect05:refs/heads/upstream-defect05
git -C local\checkouts\fw-operator merge upstream-defect05

# 4. Rebuild and verify
.\Build_V10.bat
```

## 5. Status

SDK-INT-01 enters **maintenance mode**. All reference checkouts, published artifacts, and recoverable bundles are preserved locally. No remote push, physical hardware operation, or full-flash image generation is authorized.
