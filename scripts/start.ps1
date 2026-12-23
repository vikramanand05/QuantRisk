param(
 [ValidateSet("dashboard","api","both")][string]$Service="both",
 [ValidateRange(1024,65535)][int]$ApiPort=8017,
 [ValidateRange(1024,65535)][int]$DashboardPort=8502
)
. "$PSScriptRoot/common.ps1"
if($Service -eq 'api'){Invoke-ResearchPython -m uvicorn apps.api.main:app --host 127.0.0.1 --port $ApiPort;return}
$server=$null
if($Service -eq 'both') {
 $server=Start-Process -FilePath "$pwd/.venv/Scripts/python.exe" -ArgumentList "-m uvicorn apps.api.main:app --host 127.0.0.1 --port $ApiPort" -WindowStyle Hidden -PassThru
}
try {Invoke-ResearchPython -m streamlit run apps/dashboard/app.py --server.address 127.0.0.1 --server.port $DashboardPort}
finally {if($server -and !$server.HasExited){$server.Kill($true)}}
