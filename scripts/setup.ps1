$ErrorActionPreference = "Stop"

$RootDir = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $RootDir

if (-not (Test-Path "node_modules")) {
  Write-Host "[matgen] Installing Node dependencies"
  npm install
} else {
  Write-Host "[matgen] Node dependencies already installed"
}

if ((-not (Test-Path "backend\.env")) -and (Test-Path "backend\.env.example")) {
  Copy-Item "backend\.env.example" "backend\.env"
  Write-Host "[matgen] Created backend\.env from backend\.env.example"
}

& (Join-Path $PSScriptRoot "run-backend.ps1") -PrepareOnly
