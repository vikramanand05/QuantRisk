param([string]$Python="")
$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
if (!(Test-Path .venv/Scripts/python.exe)) {
 if($Python){& $Python -m venv .venv}
 elseif(Test-Path "$env:LOCALAPPDATA/Programs/Python/Python312/python.exe"){& "$env:LOCALAPPDATA/Programs/Python/Python312/python.exe" -m venv .venv}
 elseif(Get-Command py -ErrorAction SilentlyContinue){py -3.12 -m venv .venv}
 else {throw 'Install Python 3.12 x64 or pass -Python with its full path'}
 if($LASTEXITCODE){throw 'Python 3.12 x64 required'}
}
. "$PSScriptRoot/common.ps1"
python -m pip install -r requirements.txt
if($LASTEXITCODE){throw 'Dependency installation failed'}
python -m pip install --no-deps -e .
if($LASTEXITCODE){throw 'Package installation failed'}
python -m pip check
if($LASTEXITCODE){throw 'Inconsistent environment'}
alembic upgrade head
if($LASTEXITCODE){throw 'Database migration failed'}
