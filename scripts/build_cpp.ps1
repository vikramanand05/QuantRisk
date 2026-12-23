$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
$env:Path="$pwd\.venv\Scripts;$env:Path"
if (!(Test-Path .venv/Scripts/python.exe)) {throw 'Run setup.ps1 first'}
$cmake=Get-Command cmake -ErrorAction Stop
$python=(Resolve-Path .venv/Scripts/python.exe).Path
cmake -S cpp -B build -G "Visual Studio 17 2022" -A x64 "-DPython_EXECUTABLE=$python"
if ($LASTEXITCODE) { throw 'Configure failed. Check MSVC and Windows SDK.' }
cmake --build build --config Release --parallel 1
if ($LASTEXITCODE) {throw 'Build failed'}
ctest --test-dir build -C Release --output-on-failure
if ($LASTEXITCODE) {throw 'Native tests failed'}
cmake --install build --config Release --prefix "$pwd/src"
if ($LASTEXITCODE) {throw 'Install failed'}
$env:PYTHONPATH="$pwd/src"
python -c "import _quant; print(_quant.__file__)"
if ($LASTEXITCODE) {throw 'Binding import failed'}

