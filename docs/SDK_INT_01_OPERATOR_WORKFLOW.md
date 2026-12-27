# SDK-INT-01 — Integrated Operator Workflow

## 1. Isolated Operator Checkout

Personal firmware edits now happen in a dedicated, operator-owned checkout so reference baselines stay untouched:

- **Editable operator checkout:** `local/checkouts/fw-operator` (branch `operator/main`, based on `FW-DEV-03` @ `9519bd34a1fb32dd1e523419b0d5283b7499b1c1`)
- **Preserved reference checkouts (do not edit):**
  - `local/checkouts/fw-dev-03` (`9519bd34a1fb32dd1e523419b0d5283b7499b1c1`)
  - `local/checkouts/fw-dev-02` (`4ca66554f27b5f1d18714444e6fc3da88edf7b1b`)
- Both `local/sdk.config.json` and `vscode/DSO2512G.code-workspace` now default to `fw-operator`.
- The Tkinter manager (`Launch_Manager.bat`) lists **Operator Checkout (editable, based on FW-DEV-03)** first in its baseline selector dropdown.

### Updating your operator checkout when a new baseline arrives

```powershell
# 1. Commit or keep your edits on operator/main
git -C local\checkouts\fw-operator status

# 2. Import the new accepted baseline into a NEW reference checkout (never overwrite fw-dev-03)
# 3. Fetch and merge/rebase inside fw-operator when ready:
git -C local\checkouts\fw-operator fetch ..\fw-dev-03-r1 HEAD:refs/heads/upstream-fw-dev-03-r1
git -C local\checkouts\fw-operator merge upstream-fw-dev-03-r1
```

## 2. Emulator Revision Selection

`scripts/run_emulator.py` supports selecting any isolated emulator checkout via `--emulator-dir <path>` or setting `"emulator_checkout"` in `local/sdk.config.json`.

Observed checkpoints in `C:\GitHub\DSO2512G-Emulator` (read-only audit; active branch never modified):

| Tag | Commit | Summary |
|---|---|---|
| `emu-03-checkpoint` | `828ac85` | Current SDK default (`local/checkouts/emu-03`) — FPGA acquisition state machine, dual-channel signal lab |
| `emu-04-r1-checkpoint` | `9c1b774` | Loopback TCP USB bridge, example client, SDK contract, RMS characterization |
| `emu-04-r2-checkpoint` | `62999ec` | Live FW-DEV-03 verification, WAV3/MEASX/MATH/FFT/retention transcripts |

To test against another checkpoint without disturbing EMU-04's working tree, clone detached into `local/checkouts/<tag>` and pass `--emulator-dir local\checkouts\<tag>` to `scripts/run_emulator.py`.

## 3. Unicorn Dependency-Version Discrepancy (Resolved / Documented)

- `C:\GitHub\DSO2512G-Emulator\requirements.txt` pins **`unicorn==2.1.1`**.
- `importlib.metadata.version("unicorn")` in the shared emulator `.venv` confirms **`2.1.1`** is actually installed (`capstone==5.0.3`, `pyelftools==0.31`, `pytest==9.1.1`).
- At runtime, `unicorn.__version__` prints **`2.1.0`** because of an upstream Unicorn 2.1.1 packaging quirk where the Python attribute was not bumped.
- **No environment change was made or needed** — the shared emulator `.venv` was never modified.

## 4. FW-DEV-03-R1 Status

As of 2026-12-27, no `FW-DEV-03-R1` bundle is present under `C:\Projects\2026_06_Home_lab_electronics\data\native-tests\files_dso\development\preservation\` (latest delivered folder is `FWDEV03_20261227`). When Claude delivers an accepted corrective bundle, import it into a new isolated checkout (`local/checkouts/fw-dev-03-r1`) and register it in `config/firmware.revisions.json` without modifying `fw-operator`.

## 5. Preserved SDK-01A & Integration Artifacts

- `local/sdk-01.bundle` (`f69c917`, SHA-256 `7feefe2d61c1babf3aff133d36fabb32d3739f0091e772ae9e530c98934828a7`)
- `local/sdk-01a.bundle` (`398dadf`, SHA-256 `3d6e8c4496c81460063fe13708fb0161d5eac32d075abbd3da1a3a7b88e49956`)
- `local/artifacts/published/fw-dev-02/` (Standard & DIAG, verified exact vs `HASHES.txt`)
- `local/artifacts/published/fw-dev-03/` (Standard & DIAG, verified exact vs `HASHES.txt`)
- `local/integration/INT-01/` (6 FW-INT-01 reports + `INVENTORY.md` + `INVENTORY.json`)
