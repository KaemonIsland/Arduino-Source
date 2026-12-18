# Only needed if building the controller library from the full source checkout.
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if (-not (Test-Path '..\SerialPrograms\CMakeLists.txt')) {
        throw 'This script requires the full repository checkout, not the packaged artifact.'
    }
    if (-not (Test-Path '.venv\Scripts\python.exe')) { throw 'Run setup.ps1 first.' }
    $python = (Resolve-Path '.venv\Scripts\python.exe').Path
    & $python -m pip install pybind11
    if ($LASTEXITCODE -ne 0) { throw 'pybind11 installation failed.' }
    cmake -S ../SerialPrograms -B ../SerialPrograms/bin-pokautplus -G "Visual Studio 17 2022" -A x64 -DPA_CORE_ONLY=ON -DPA_PYTHON_BINDINGS=ON -DCOMMAND_LINE_EXE=OFF -DPA_ASSEMBLY_LISTINGS=OFF "-DPython_EXECUTABLE=$python"
    if ($LASTEXITCODE -ne 0) { throw 'Native CMake configuration failed.' }
    cmake --build ../SerialPrograms/bin-pokautplus --config Release --target _pa_core --parallel
    if ($LASTEXITCODE -ne 0) { throw 'Native controller build failed.' }
    Push-Location ../SerialPrograms/Source/PythonBindings
    try {
        & $python -c "from pokemon_automation._core import core; print(core())"
        if ($LASTEXITCODE -ne 0) { throw 'Native controller import failed.' }
    } finally {
        Pop-Location
    }
} finally {
    Pop-Location
}
