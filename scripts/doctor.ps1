$ErrorActionPreference = "Stop"

$RootDir = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $RootDir

Write-Host "[matgen] Node: $(node --version)"
Write-Host "[matgen] npm: $(npm --version)"

if ($env:MATGEN_URANIA_COMMAND) {
  Write-Host "[matgen] Urania runtime: $env:MATGEN_URANIA_COMMAND"
} elseif (Test-Path "vendor\urania\urania.exe") {
  Write-Host "[matgen] Urania runtime: vendor\urania\urania.exe"
} else {
  Write-Host "[matgen] Urania runtime: set MATGEN_URANIA_COMMAND to a Windows-compatible runtime"
}

$VenvPython = Join-Path $RootDir ".venv\Scripts\python.exe"
if (Test-Path $VenvPython) {
  & $VenvPython -c "import fastapi, uvicorn"
  Write-Host "[matgen] Backend Python: .venv is usable"
} else {
  Write-Host "[matgen] Backend Python: will be prepared by npm run setup:win"
}

npm run build
