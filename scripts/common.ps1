$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
if(!(Test-Path .venv/Scripts/python.exe)){throw 'Run scripts/setup.ps1'}
$env:Path="$pwd\.venv\Scripts;$env:Path"
$env:PYTHONPATH="$pwd\src;$pwd"
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='4'
python -c "import sys; assert sys.version_info[:2] == (3,12)"
if($LASTEXITCODE){throw 'Python 3.12 required'}
function Invoke-ResearchPython {
 & python @args
 if($LASTEXITCODE){throw "Python step failed ($args)"}
}
