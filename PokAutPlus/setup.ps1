$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if (-not (Test-Path '.venv\Scripts\python.exe')) {
        py -3.12 -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Install 64-bit Python 3.12 first.' }
    }
    $python = (Resolve-Path '.venv\Scripts\python.exe').Path
    & $python -c "import struct,sys; assert sys.version_info[:2] == (3,12) and struct.calcsize('P') == 8, 'Python 3.12 x64 required'"
    if ($LASTEXITCODE -ne 0) { throw 'The virtual environment must be Python 3.12 x64.' }
    & $python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    Write-Host 'Setup complete. Try .\run.ps1 plugins or .\run.ps1 probe --fake --tap-right.'
} finally {
    Pop-Location
}
