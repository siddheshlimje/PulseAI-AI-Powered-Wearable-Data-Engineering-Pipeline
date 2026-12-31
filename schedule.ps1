# Optional. Run from PowerShell as your regular Windows user.
param([switch]$Csv)
$ErrorActionPreference = 'Stop'
$python = if (Get-Command py -ErrorAction SilentlyContinue) {
    py -3 -c "import sys;print(sys.executable)"
} else {
    python -c "import sys;print(sys.executable)"
}
if (!$python) { throw 'Install Python 3.10 or newer first.' }
$mode = if ($Csv) {'csv'} else {'demo'}
$script = Join-Path $PSScriptRoot 'morning.py'
$action = New-ScheduledTaskAction -Execute $python -Argument ('"' + $script + '" ' + $mode) -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Daily -At '07:00'
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "PulseMorning-$mode" -Action $action -Trigger $trigger -Settings $settings
