param([switch]$Refresh)
. "$PSScriptRoot/common.ps1"
if($Refresh){Invoke-ResearchPython -m quantrisk.data.download --refresh}
else{Invoke-ResearchPython -m quantrisk.data.download}
Invoke-ResearchPython -m quantrisk.data.prepare
