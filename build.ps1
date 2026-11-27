# Build the Windows app and installer.   Run from the project root:  .\build.ps1
#
# 1. checks content and runs the tests
# 2. prerenders every lesson's math into build\math_cache (shipped with the app)
# 3. PyInstaller  -> dist\CalcLearningApp\CalcLearningApp.exe
# 4. zips it      -> dist\CalcLearningApp-<version>-win64.zip
# 5. Inno Setup   -> dist\CalcLearningApp-Setup-<version>.exe   (skipped if not installed)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Invoke-Step($what, [scriptblock]$cmd) {
    Write-Host "`n== $what" -ForegroundColor Cyan
    # Tools like PyInstaller log progress on stderr, which Windows PowerShell 5.1 would
    # treat as an error under "Stop". Print it as plain text and judge by the exit code.
    $ErrorActionPreference = "Continue"
    & $cmd 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE) { throw "$what failed (exit code $LASTEXITCODE)" }
}

$version = (python -c "import app; print(app.__version__)").Trim()
Write-Host "Building Calc Learning App $version"

Invoke-Step "Checking content" { python -m tools.validate_content }
Invoke-Step "Running tests" { python -m pytest -q }
Invoke-Step "Prerendering lesson math" { python -m app.prerender --out build\math_cache }
Invoke-Step "Building app with PyInstaller" { python -m PyInstaller --noconfirm --clean CalcLearningApp.spec }

$zip = "dist\CalcLearningApp-$version-win64.zip"
Write-Host "`n== Zipping $zip" -ForegroundColor Cyan
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path dist\CalcLearningApp -DestinationPath $zip

$iscc = (Get-Command iscc -ErrorAction SilentlyContinue).Source
if (-not $iscc) {
    $iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
              "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
              "$env:ProgramFiles\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if ($iscc) {
    Invoke-Step "Building installer with Inno Setup" { & $iscc /Q "/DAppVersion=$version" installer.iss }
} else {
    Write-Host "`nInno Setup not found: skipped the installer (the zip still works)." -ForegroundColor Yellow
}

Write-Host "`nDone. Output in dist\:" -ForegroundColor Green
Get-ChildItem dist -File | ForEach-Object { "  {0}  ({1:N0} MB)" -f $_.Name, ($_.Length / 1MB) }
