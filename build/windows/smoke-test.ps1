<#
  Verify that the frozen app actually starts: health endpoint, served SPA, and
  user data written outside the install directory. Run after build.ps1.
#>
$ErrorActionPreference = 'Stop'

$BuildDir = $PSScriptRoot
$Exe = Join-Path $BuildDir 'dist\watchdeck\watchdeck.exe'
if (-not (Test-Path $Exe)) {
  throw "Built app not found at $Exe. Run build.ps1 first."
}

$port = Get-Random -Minimum 20000 -Maximum 30000
$dataDir = Join-Path $env:TEMP "watchdeck-smoke-$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory -Path $dataDir -Force | Out-Null

$env:WATCHDECK_DATA_DIR = $dataDir
$env:WATCHDECK_NO_TRAY = '1'
$env:WATCHDECK_NO_BROWSER = '1'
$env:PORT = "$port"

$proc = Start-Process -FilePath $Exe -ArgumentList '--no-tray', '--no-browser' -PassThru
try {
  $base = "http://127.0.0.1:$port"
  $healthy = $false
  for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Milliseconds 500
    $proc.Refresh()
    if ($proc.HasExited) {
      throw "watchdeck exited early with code $($proc.ExitCode). See $dataDir\watchdeck.log"
    }
    try {
      $response = Invoke-RestMethod "$base/api/health" -TimeoutSec 2
      if ($response.status -eq 'ok') {
        $healthy = $true
        break
      }
    } catch {
      # Server not listening yet.
    }
  }
  if (-not $healthy) {
    throw "watchdeck did not become healthy. See $dataDir\watchdeck.log"
  }

  $index = Invoke-WebRequest "$base/" -TimeoutSec 5 -UseBasicParsing
  if ($index.Content -notmatch '<title>watchdeck</title>') {
    throw 'The SPA was not served from the frozen app.'
  }

  if (-not (Test-Path (Join-Path $dataDir 'watchdeck.db'))) {
    throw 'SQLite database was not created in the user data directory.'
  }

  Write-Host "Smoke test passed on port $port"
} finally {
  if (-not $proc.HasExited) {
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
  }
  Start-Sleep -Milliseconds 500
  Remove-Item -Recurse -Force $dataDir -ErrorAction SilentlyContinue
}
