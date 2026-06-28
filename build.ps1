$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPath = Join-Path $projectRoot ".venv"
$pythonPath = Join-Path $venvPath "Scripts\python.exe"

if (-not (Test-Path $pythonPath)) {
    python -m venv $venvPath
}

& $pythonPath -m pip install --upgrade pip
& $pythonPath -m pip install -r (Join-Path $projectRoot "requirements-build.txt")

& $pythonPath -m PyInstaller `
    --noconfirm `
    --clean `
    (Join-Path $projectRoot "CopyBoard.spec")

Write-Host ""
Write-Host "CopyBoard executable:"
Write-Host (Join-Path $projectRoot "dist\CopyBoard.exe")
