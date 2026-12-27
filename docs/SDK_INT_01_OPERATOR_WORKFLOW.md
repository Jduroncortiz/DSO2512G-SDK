# SDK-INT-01 — Integrated Operator Workflow (Final)

## 1. Active Workspace Revisions

| Role | Path | Branch / Tag | Commit |
|---|---|---|---|
| **Operator firmware (editable)** | `local/checkouts/fw-operator` | `operator/main` | `9519bd34a1fb32dd1e523419b0d5283b7499b1c1` |
| **FW-DEV-03-R1 reference (immutable)** | `local/checkouts/fw-dev-03-r1-reference` | `feature/fw-dev-03-r1-integration-fixes` | `2ef22a2d26aed9c70c78d5d8ff7f665238c6aec9` |
| **FW-DEV-03 reference** | `local/checkouts/fw-dev-03` | `feature/fw-dev-03-dsp-and-retained-captures` | `9519bd34a1fb32dd1e523419b0d5283b7499b1c1` |
| **FW-DEV-02 reference** | `local/checkouts/fw-dev-02` | `feature/fw-dev-02-navigation-and-measurements` | `4ca66554f27b5f1d18714444e6fc3da88edf7b1b` |
| **Emulator (default)** | `local/checkouts/emu-int-01-final` | `int-01-final-checkpoint` | `44be9466434afd5b2358d8a3579bb43262a58a7e` |
| **Emulator (previous INT-01)** | `local/checkouts/emu-int-01` | `int-01-checkpoint` | `ef6133f54dd6bbd1ba24ce77f0e22f988e35ab96` |
| **Emulator (EMU-03 reference)** | `local/checkouts/emu-03` | `emu-03-checkpoint` | `828ac85fa677877802ed8052a21e91b2ca061ed1` |

## 2. FW-DEV-03-R1 Qualified Artifacts (`local/artifacts/published/fw-dev-03-r1/`)

| Artifact | Size (B) | SHA-256 |
|---|---:|---|
| `v10_app.bin` (Standard) | `117,332` | `6ee5c710b1a9534b043f4208439e537c83aee3b0c91dd962525e1feb5f58fced` |
| `v10_app.elf` (Standard) | `163,996` | `f19bdef917ca65b03ae126091510966c61e5ce88ddf0552d5d7ec6064b345f5d` |
| `v10_app_DIAG.bin` (DIAG) | `117,604` | `b4511dfbf9e33bbbdb0c16800c3eb251bffdfe1839f2de51aacf83a04d9ce09a` |
| `v10_app_DIAG.elf` (DIAG) | `164,424` | `7cc937e9a58d8a3c535f2c93b4a05398506d5321d6682d801845d53892de068f` |

- Warnings: `0` (`-Wall -Wextra -Werror`)
- Undefined symbols: `0`
- Stack check: `main` bound **`2,368 B`** vs **`4,096 B`** SVC stack (**`1,728 B` headroom**)
- Linker layout: entry `0x80000000`, `__image_end` `0x80030000`, `__exc_stacks_low` `0x8003ec00` (**`60,416 B` gap**), SVC stack `0x8003f000..0x80040000` (`4,096 B`)

## 3. Daily Operator Workflow

- **Edit personal C code:** open `Open_Workspace.bat`, edit under `local/checkouts/fw-operator/v10_firmware/`.
- **Compile:** `Build_V10.bat` (Standard), `Build_V10_DIAG.bat` (DIAG), `Clean_Build.bat` (clean), or `Launch_Manager.bat` (GUI).
- **Run in emulator:** `Run_Emulator.bat` (default: `emu-int-01-final`), or `Build_And_Run.bat` (refuses stale firmware on compile error).
- **Select emulator revision:** edit `"emulator_checkout"` in `local/sdk.config.json` or pass `--emulator-dir local\checkouts\emu-03` to `scripts/run_emulator.py`.
- **Virtual USB TCP bridge:** `127.0.0.1:15120` via `local\checkouts\emu-int-01-final\examples\usb_client_demo.py --host 127.0.0.1 --port 15120`.
- **Preserve personal changes:** commit edits on `operator/main` inside `local/checkouts/fw-operator`. Do **not** edit `fw-dev-03-r1-reference`, `fw-dev-03`, or `fw-dev-02`. Merge `fw-dev-03-r1-reference` into `fw-operator` only when you choose.

## 4. Remaining Notes / Open Items

- **Unicorn version note:** `requirements.txt` pins `unicorn==2.1.1` and `importlib.metadata.version("unicorn")` confirms **`2.1.1`** installed; runtime `unicorn.__version__` prints `2.1.0` (upstream packaging quirk). No venv changes made.
- **Physical hardware:** not qualified; no full-flash images generated.
- **Live R1 protocol/DSP qualification:** coordinated with Antigravity using `local/artifacts/published/fw-dev-03-r1/v10_app.bin`.
