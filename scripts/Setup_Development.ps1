# DSO2512G-SDK — Idempotent local development environment setup
# Usage:
#   powershell -ExecutionPolicy Bypass -File scripts\Setup_Development.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\Setup_Development.ps1 -CheckOnly
#   powershell -ExecutionPolicy Bypass -File scripts\Setup_Development.ps1 -StockBody "C:\path\to\stock_body.bin"
param(
    [string]$StockBody = "",
    [string]$FirmwareCheckout = "",
    [switch]$SkipDownload,
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
$SdkRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$ManifestPath = Join-Path $SdkRoot "config\inputs.manifest.json"
$ExampleConfig = Join-Path $SdkRoot "config\sdk.config.example.json"
$LocalConfig = Join-Path $SdkRoot "local\sdk.config.json"

Write-Host "=== DSO2512G-SDK Environment Setup ===" -ForegroundColor Cyan
Write-Host "SDK Root: $SdkRoot"

if (-not (Test-Path $ManifestPath)) {
    throw "Missing inputs manifest: $ManifestPath"
}
$manifest = Get-Content $ManifestPath -Raw | ConvertFrom-Json

# 1. Disk space check
$drive = (Get-Item $SdkRoot).PSDrive
$freeGB = [math]::Round(([System.IO.DriveInfo]::new($drive.Root)).AvailableFreeSpace / 1GB, 2)
Write-Host "[1/6] Disk space on $($drive.Root): $freeGB GB free"
if ($freeGB -lt 1.5 -and -not $CheckOnly) {
    Write-Warning "Low disk space (< 1.5 GB free). Avoid downloading large toolchains without freeing space first."
}

# 2. Load or initialize local config (never committed)
if (-not (Test-Path $LocalConfig)) {
    if ($CheckOnly) {
        Write-Warning "Local config missing: $LocalConfig (copy from config\sdk.config.example.json)"
        $cfg = Get-Content $ExampleConfig -Raw | ConvertFrom-Json
    } else {
        New-Item -ItemType Directory -Force -Path (Split-Path $LocalConfig) | Out-Null
        Copy-Item -LiteralPath $ExampleConfig -Destination $LocalConfig -Force
        Write-Host "      Created local config: $LocalConfig"
        $cfg = Get-Content $LocalConfig -Raw | ConvertFrom-Json
    }
} else {
    $cfg = Get-Content $LocalConfig -Raw | ConvertFrom-Json
}

if ($StockBody -ne "" -and -not $CheckOnly) {
    $cfg.stock_body_path = $StockBody
    $cfg | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $LocalConfig -Encoding UTF8
}
if ($FirmwareCheckout -ne "" -and -not $CheckOnly) {
    $cfg.firmware_checkout = $FirmwareCheckout
    $cfg | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $LocalConfig -Encoding UTF8
}

function Resolve-SdkPath([string]$raw) {
    if ([string]::IsNullOrWhiteSpace($raw)) { return "" }
    $exp = [Environment]::ExpandEnvironmentVariables($raw)
    if ([System.IO.Path]::IsPathRooted($exp)) { return $exp }
    return [System.IO.Path]::GetFullPath((Join-Path $SdkRoot $exp))
}

# 3. Check ARM GCC toolchain
$xpackDir = Resolve-SdkPath $cfg.xpack_gcc_dir
$gccExe = Join-Path $xpackDir "bin\arm-none-eabi-gcc.exe"
$missing = @()
if (-not (Test-Path $gccExe)) {
    $pathGcc = Get-Command arm-none-eabi-gcc -ErrorAction SilentlyContinue
    if ($pathGcc) {
        $gccExe = $pathGcc.Source
        Write-Host "[2/6] ARM GCC found on PATH: $gccExe"
    } else {
        Write-Host "[2/6] ARM GCC NOT FOUND at $gccExe" -ForegroundColor Yellow
        if (-not $CheckOnly -and -not $SkipDownload) {
            if ($freeGB -lt 2.0) {
                throw "Insufficient free disk space ($freeGB GB) to download and extract xPack ARM GCC (~1.5 GB temporary). Free space or pass -SkipDownload."
            }
            $dlDir = Join-Path $SdkRoot "local\toolchains\downloads"
            $tcDir = Join-Path $SdkRoot "local\toolchains"
            New-Item -ItemType Directory -Force -Path $dlDir | Out-Null
            $zipPath = Join-Path $dlDir $manifest.toolchain.win32_x64_archive
            Write-Host "      Downloading $($manifest.toolchain.name) $($manifest.toolchain.version)..."
            Invoke-WebRequest -Uri $manifest.toolchain.win32_x64_url -OutFile $zipPath -UseBasicParsing
            $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $zipPath).Hash.ToLower()
            $expected = $manifest.toolchain.win32_x64_sha256.ToLower()
            if ($actual -ne $expected) {
                Remove-Item -LiteralPath $zipPath -Force -ErrorAction SilentlyContinue
                throw "SHA-256 mismatch for ARM GCC archive! got=$actual expected=$expected"
            }
            Expand-Archive -LiteralPath $zipPath -DestinationPath $tcDir -Force
            Remove-Item -LiteralPath $zipPath -Force
            $gccExe = Join-Path $xpackDir "bin\arm-none-eabi-gcc.exe"
        } else {
            $missing += "arm-none-eabi-gcc (xPack $($manifest.toolchain.version))"
        }
    }
}
if (Test-Path $gccExe) {
    $gccVer = (& $gccExe --version | Select-Object -First 1)
    Write-Host "[2/6] ARM GCC OK: $gccVer" -ForegroundColor Green
    if ($gccVer -notmatch "14\.2\.1") {
        Write-Warning "Compiler is not reference xPack GCC 14.2.1-1.1; binary hashes may differ."
    }
}

# 4. Check GNU Make and POSIX utilities
$btDir = Resolve-SdkPath $cfg.build_tools_dir
$makeExe = Join-Path $btDir "bin\make.exe"
if (-not (Test-Path $makeExe)) {
    $pathMake = Get-Command make -ErrorAction SilentlyContinue
    if ($pathMake) { $makeExe = $pathMake.Source }
}
if (Test-Path $makeExe) {
    $makeVer = (& $makeExe --version | Select-Object -First 1)
    Write-Host "[3/6] GNU Make OK: $makeVer" -ForegroundColor Green
} else {
    Write-Host "[3/6] GNU Make NOT FOUND" -ForegroundColor Yellow
    $missing += "GNU make (xPack Windows Build Tools $($manifest.build_tools.version))"
}

$posixDir = Resolve-SdkPath $cfg.posix_bin_dir
$posixOk = $true
foreach ($util in @("sh.exe", "mkdir.exe", "rm.exe", "tee.exe", "cmp.exe", "printf.exe", "test.exe")) {
    if (-not (Test-Path (Join-Path $posixDir $util))) {
        $posixOk = $false
        $missing += "POSIX util: $util in $posixDir"
    }
}
if ($posixOk) {
    Write-Host "[4/6] POSIX shell utilities OK: $posixDir" -ForegroundColor Green
} else {
    Write-Host "[4/6] Some POSIX shell utilities missing in $posixDir" -ForegroundColor Yellow
}

# 5. Check Python and Emulator venv (READ-ONLY — never installs into shared EMU venv)
$pyCmd = Get-Command $cfg.python_exe -ErrorAction SilentlyContinue
if ($pyCmd) {
    Write-Host "[5/6] Python OK: $(& $pyCmd.Source --version)" -ForegroundColor Green
} else {
    $missing += "python"
}
$emuPy = Resolve-SdkPath $cfg.emulator_python
if (Test-Path $emuPy) {
    $emuCheck = & $emuPy -c "import unicorn, capstone, elftools, tkinter; print('OK unicorn=' + unicorn.__version__ + ' capstone=' + capstone.__version__ + ' tk=' + str(tkinter.TkVersion))" 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[5/6] Emulator venv OK: $emuCheck" -ForegroundColor Green
    } else {
        Write-Warning "Emulator venv check failed: $emuCheck"
        $missing += "emulator Python dependencies"
    }
} else {
    Write-Host "[5/6] Emulator venv NOT FOUND: $emuPy" -ForegroundColor Yellow
    $missing += "emulator venv ($emuPy)"
}

# 6. Verify stock-derived local input
$sb = Resolve-SdkPath $cfg.stock_body_path
if ($sb -and (Test-Path $sb)) {
    $actualSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $sb).Hash.ToLower()
    $expectedSha = $manifest.stock_body.expected_sha256.ToLower()
    $actualLen = (Get-Item -LiteralPath $sb).Length
    if ($actualSha -eq $expectedSha -and $actualLen -eq $manifest.stock_body.expected_size_bytes) {
        Write-Host "[6/6] Stock body OK: $actualLen B, SHA-256 verified" -ForegroundColor Green
    } else {
        Write-Host "[6/6] Stock body MISMATCH! size=$actualLen sha=$actualSha" -ForegroundColor Red
        $missing += "verified stock_body.bin ($expectedSha)"
    }
} else {
    Write-Host "[6/6] Stock body NOT CONFIGURED (set stock_body_path in local\sdk.config.json)" -ForegroundColor Yellow
    $missing += "stock_body_path in local\sdk.config.json"
}

Write-Host ""
if ($missing.Count -gt 0) {
    Write-Host "Setup status: INCOMPLETE ($($missing.Count) item(s) missing):" -ForegroundColor Yellow
    foreach ($m in $missing) { Write-Host "  - $m" -ForegroundColor Yellow }
    Write-Host "Recovery: run Setup_Development.ps1 with -StockBody <path> or check docs\OPERATOR_GUIDE.md"
    exit 1
} else {
    Write-Host "Setup status: READY" -ForegroundColor Green
    exit 0
}
