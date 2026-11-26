<#
  Build the Windows installer from a Windows machine (or GitHub Actions).
  Requires: Python 3.12+, Node/npm, Inno Setup 6.
  Output: build/windows/installer/WatchDeckSetup-*.exe
#>
$ErrorActionPreference = 'Stop'

$BuildDir = $PSScriptRoot
$Root = (Resolve-Path (Join-Path $BuildDir '..\..')).Path
$Backend = Join-Path $Root 'backend'
$Frontend = Join-Path $Root 'frontend'
$Venv = Join-Path $BuildDir '.venv'
$PythonExe = Join-Path $Venv 'Scripts\python.exe'

function Assert-LastExitCode {
  if ($LASTEXITCODE -ne 0) { throw "Command failed with exit code $LASTEXITCODE" }
}

Write-Host '==> Building frontend'
Push-Location $Frontend
try {
  npm ci
  Assert-LastExitCode
  npm run build
  Assert-LastExitCode
} finally {
  Pop-Location
}

Write-Host '==> Preparing Python build environment'
if (-not (Test-Path $PythonExe)) {
  & (Get-Command python).Source -m venv $Venv
  Assert-LastExitCode
}
& $PythonExe -m pip install --upgrade pip
Assert-LastExitCode
& $PythonExe -m pip install -r (Join-Path $BuildDir 'requirements-build.txt')
Assert-LastExitCode
& $PythonExe -m pip install -e $Backend
Assert-LastExitCode

Write-Host '==> Generating icon'
& $PythonExe (Join-Path $BuildDir 'make_icon.py') (Join-Path $BuildDir 'watchdeck.ico')
Assert-LastExitCode

Write-Host '==> Freezing app with PyInstaller'
Remove-Item -Recurse -Force (Join-Path $BuildDir 'dist') -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force (Join-Path $BuildDir 'build') -ErrorAction SilentlyContinue
Push-Location $BuildDir
try {
  & $PythonExe -m PyInstaller --noconfirm watchdeck.spec
  Assert-LastExitCode
} finally {
  Pop-Location
}

Write-Host '==> Compiling installer with Inno Setup'
$issc = @(
  "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
  "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
  "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $issc) {
  throw 'Inno Setup 6 was not found. Install it from https://jrsoftware.org/isdl.php'
}
& $issc (Join-Path $BuildDir 'watchdeck.iss')
Assert-LastExitCode

Write-Host '==> Done: build/windows/installer/WatchDeckSetup-*.exe'
