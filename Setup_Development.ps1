# Top-level entry point for idempotent DSO2512G-SDK setup
param(
    [string]$StockBody = "",
    [string]$FirmwareCheckout = "",
    [switch]$SkipDownload,
    [switch]$CheckOnly
)
& (Join-Path $PSScriptRoot "scripts\Setup_Development.ps1") @PSBoundParameters
exit $LASTEXITCODE
