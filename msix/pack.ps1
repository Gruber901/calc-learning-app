# Package the PyInstaller build as an MSIX for the Microsoft Store.
# build.ps1 -Msix runs this after PyInstaller; it can also be run on its own (from the
# project root) to repackage an existing dist\CalcLearningApp:   .\msix\pack.ps1
#
# Output: dist\CalcLearningApp-<version>.msix, unsigned. The Store signs it after
# certification. build\msix_layout\ is the unpacked package, which you can install
# for testing with Developer Mode on:
#   Add-AppxPackage -Register build\msix_layout\AppxManifest.xml
# Needs the Windows 10/11 SDK (makeappx.exe, makepri.exe).
param([string]$Version)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not $Version) { $Version = (python -c "import app; print(app.__version__)").Trim() }
$parts = $Version.Split(".")
while ($parts.Count -lt 3) { $parts += "0" }
$msixVersion = ($parts[0..2] -join ".") + ".0"      # the Store wants the 4th part to be 0

if (-not (Test-Path dist\CalcLearningApp\CalcLearningApp.exe)) {
    throw "dist\CalcLearningApp is missing: run .\build.ps1 first."
}

# Newest SDK that has both tools.
$sdk = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64" -Directory -ErrorAction SilentlyContinue |
    Where-Object { (Test-Path "$_\makeappx.exe") -and (Test-Path "$_\makepri.exe") } |
    Sort-Object { [version]$_.Parent.Name } -Descending | Select-Object -First 1
if (-not $sdk) { throw "Windows SDK not found (needs makeappx.exe and makepri.exe). Install the Windows 11 SDK." }
$makeappx = "$($sdk.FullName)\makeappx.exe"
$makepri = "$($sdk.FullName)\makepri.exe"

function Invoke-Tool($exe) {
    # makeappx lists every file it packs; only show the output if the tool fails.
    $log = & $exe @args 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE) {
        $log | Select-Object -Last 30 | Out-Host
        throw "$(Split-Path $exe -Leaf) failed (exit code $LASTEXITCODE)"
    }
}

# Fill in the manifest.
$id = Get-Content msix\store_identity.json -Raw | ConvertFrom-Json
if ($id.Publisher -eq "CN=CalcLearningAppDev") {
    Write-Host "store_identity.json still has the placeholder identity: fine for testing, but the Store will reject it." -ForegroundColor Yellow
}
$manifest = (Get-Content msix\AppxManifest.xml -Raw).
    Replace("{Name}", $id.Name).
    Replace("{Publisher}", [Security.SecurityElement]::Escape($id.Publisher)).
    Replace("{PublisherDisplayName}", [Security.SecurityElement]::Escape($id.PublisherDisplayName)).
    Replace("{Version}", $msixVersion)
$utf8 = New-Object System.Text.UTF8Encoding($false)

# resources.pri maps Assets\X.png to the scale-*/targetsize-* files. It's built from a
# small folder with just the manifest and Assets, so makepri doesn't index the app's files.
$pri = "build\msix_pri"
if (Test-Path $pri) { Remove-Item $pri -Recurse -Force }
New-Item -ItemType Directory $pri | Out-Null
Copy-Item msix\Assets "$pri\Assets" -Recurse
[IO.File]::WriteAllText((Join-Path (Resolve-Path $pri) "AppxManifest.xml"), $manifest, $utf8)

$layout = "build\msix_layout"
if (Test-Path $layout) {
    Get-AppxPackage -Name $id.Name -ErrorAction SilentlyContinue | Where-Object InstallLocation -eq (Resolve-Path $layout).Path |
        ForEach-Object { throw "A test install is registered from $layout. Remove it first: Get-AppxPackage $($id.Name) | Remove-AppxPackage" }
    Remove-Item $layout -Recurse -Force
}
Write-Host "`n== Laying out the package in $layout" -ForegroundColor Cyan
Copy-Item dist\CalcLearningApp $layout -Recurse
Copy-Item msix\Assets "$layout\Assets" -Recurse
[IO.File]::WriteAllText((Join-Path (Resolve-Path $layout) "AppxManifest.xml"), $manifest, $utf8)

Write-Host "`n== Indexing tile images (makepri)" -ForegroundColor Cyan
Invoke-Tool $makepri createconfig /cf "$pri\priconfig.xml" /dq en-US /o
# Keep every scale in one resources.pri: split resources.scale-200.pri files only work
# in an .msixbundle, and this is a single package.
$cfg = Get-Content "$pri\priconfig.xml" -Raw
[IO.File]::WriteAllText((Resolve-Path "$pri\priconfig.xml"), ($cfg -replace '(?s)\s*<packaging>.*?</packaging>', ''), $utf8)
Invoke-Tool $makepri new /pr $pri /cf "$pri\priconfig.xml" /mn "$pri\AppxManifest.xml" /of "$layout\resources.pri" /o

$out = "dist\CalcLearningApp-$Version.msix"
Write-Host "`n== Packing $out (makeappx)" -ForegroundColor Cyan
Invoke-Tool $makeappx pack /d $layout /p $out /o
Write-Host ("`nMSIX ready: {0} ({1:N0} MB), version {2}" -f $out, ((Get-Item $out).Length / 1MB), $msixVersion) -ForegroundColor Green
