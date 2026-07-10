param(
  [switch]$PrepareOnly
)

$ErrorActionPreference = "Stop"

$RootDir = Resolve-Path (Join-Path $PSScriptRoot "..")
$BackendDir = Join-Path $RootDir "backend"
$Port = if ($env:MATGEN_BACKEND_PORT) { $env:MATGEN_BACKEND_PORT } else { "8000" }
$HostName = if ($env:MATGEN_BACKEND_HOST) { $env:MATGEN_BACKEND_HOST } else { "127.0.0.1" }

function Test-BackendPython {
  param([string]$PythonBin)
  if (-not (Test-Path $PythonBin)) { return $false }
  & $PythonBin -c "import sys; assert sys.version_info >= (3, 10); import fastapi, uvicorn" *> $null
  return $LASTEXITCODE -eq 0
}

function New-BackendVenv {
  $VenvDir = Join-Path $RootDir ".venv"
  $BootstrapPython = if ($env:MATGEN_PYTHON) { $env:MATGEN_PYTHON } else { "python" }

  Write-Host "[matgen] Preparing backend virtual environment at $VenvDir"
  & $BootstrapPython -m venv $VenvDir
  & (Join-Path $VenvDir "Scripts\python.exe") -m pip install --upgrade pip
  & (Join-Path $VenvDir "Scripts\python.exe") -m pip install -r (Join-Path $BackendDir "requirements.txt")
}

$LocalVenvPython = Join-Path $RootDir ".venv\Scripts\python.exe"

if ($env:MATGEN_PYTHON) {
  $PythonBin = $env:MATGEN_PYTHON
} elseif (Test-BackendPython $LocalVenvPython) {
  $PythonBin = $LocalVenvPython
} else {
  New-BackendVenv
  $PythonBin = $LocalVenvPython
}

if (-not $env:MATGEN_AGENT_COMMAND) {
  $BundledPiExe = Join-Path $RootDir "vendor\pi\pi.exe"
  $BundledUraniaExe = Join-Path $RootDir "vendor\urania\urania.exe"
  if (Test-Path $BundledPiExe) {
    $env:MATGEN_AGENT_COMMAND = $BundledPiExe
  } elseif (Test-Path $BundledUraniaExe) {
    $env:MATGEN_AGENT_COMMAND = $BundledUraniaExe
  }
}

if (-not $env:MATGEN_AGENT_EXTENSION) {
  $ExtensionJs = Join-Path $RootDir "urania-extensions\urania-tools.js"
  $ExtensionTs = Join-Path $RootDir "urania-extensions\urania-tools.ts"
  if (Test-Path $ExtensionJs) {
    $env:MATGEN_AGENT_EXTENSION = $ExtensionJs
  } elseif (Test-Path $ExtensionTs) {
    $env:MATGEN_AGENT_EXTENSION = $ExtensionTs
  }
}

if (-not $env:MATGEN_RASPA3_COMMAND) {
  $RaspaExe = Join-Path $RootDir "vendor\raspa3\bin\raspa3.exe"
  if (Test-Path $RaspaExe) {
    $env:MATGEN_RASPA3_COMMAND = $RaspaExe
  }
}

if (-not $env:MATGEN_DATA_DIR) {
  $env:MATGEN_DATA_DIR = Join-Path $HOME ".matgen\data"
}

if ($PrepareOnly) {
  Write-Host "[matgen] Backend runtime ready: $PythonBin"
  exit 0
}

Write-Host "[matgen] Backend python: $PythonBin"
Set-Location $BackendDir
& $PythonBin -m uvicorn app.main:app --reload --host $HostName --port $Port
