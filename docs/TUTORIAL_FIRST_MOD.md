# Hands-On Tutorial: Your First Firmware Modification

This tutorial walks you from opening a C source file to seeing your change reflected in the DSO2512G emulator.

## Prerequisites

- `Setup_Development.ps1 -CheckOnly` reports `Setup status: READY`.

## Step 1 — Create a personal branch in the isolated checkout

```powershell
cd C:\GitHub\DSO2512G-SDK
git -C local\checkouts\fw-dev-02 checkout -b tutorial/my-first-mod
```

## Step 2 — Build the unmodified baseline

```powershell
.\Build_V10.bat
```
Record the printed `BIN` SHA-256 hash.

## Step 3 — Edit a visible diagnostic string in C

Open `local\checkouts\fw-dev-02\v10_firmware\targets\v10_app\app_view.c` in VS Code (`.\Open_Workspace.bat`).
Find a short status string (for example, `"WAITING FOR TRIGGER"` or the title banner in `draw_top` / `app_view_draw`) and change a few characters to something clearly identifiable, such as `"SDK01 TEST OK"`.
Save the file.

## Step 4 — Recompile using the SDK

```powershell
.\Build_V10.bat
```
Verify two things in the output:
1. `Source` reports `dirty=True` (the build manifest distinguishes modified working trees from clean commits).
2. The `BIN` SHA-256 hash **changed** from Step 2.

## Step 5 — Execute in the emulator

```powershell
.\Run_Emulator.bat
```
Or run headless to capture a screenshot:
```powershell
python scripts\run_emulator.py --variant standard --signal sine --max-insns 3000000 --screenshot local\logs\tutorial.ppm
```

## Step 6 — Revert or keep your change

To return to clean source:
```powershell
git -C local\checkouts\fw-dev-02 checkout -- v10_firmware/targets/v10_app/app_view.c
```
To keep your change, commit it on your personal branch (`tutorial/my-first-mod`).
