$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if (-not (Test-Path '.venv\Scripts\python.exe')) {
        throw 'Run setup.ps1 first.'
    }
    & '.\.venv\Scripts\python.exe' -m pokautplus @args
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
