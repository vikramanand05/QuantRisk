. "$PSScriptRoot/common.ps1"
Invoke-ResearchPython -m pytest -q
if((Test-Path build/CTestTestfile.cmake) -and (Test-Path build/Release/unit.exe)){
 ctest --test-dir build -C Release --output-on-failure
 if($LASTEXITCODE){throw 'Native tests failed'}
}
else {Write-Warning "No Release GoogleTest executable in build/Release. Run scripts/build_cpp.ps1 or use the Docker native target."}
