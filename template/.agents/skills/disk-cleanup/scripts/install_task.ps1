# Run disk_cleanup.py --apply for one project every day on this machine (Windows Task Scheduler).
# Usage: powershell -ExecutionPolicy Bypass -File install_task.ps1 [-Project <root>] [-At 04:30] [-Remove]
param(
    [string]$Project = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path,
    [string]$At = '04:30',
    [switch]$Remove
)
$ErrorActionPreference = 'Stop'
$Project = (Resolve-Path $Project).Path
if (!(Test-Path (Join-Path $Project '.git'))) { throw "Not a project root with git: $Project" }
$name = 'Game cleanup - ' + (Split-Path $Project -Leaf)
if ($Remove) {
    Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue
    "Removed $name"
    return
}
$script = Join-Path $PSScriptRoot 'disk_cleanup.py'
# pyw runs without a console window; fall back to py or a real python (not the Store alias).
$python = $null; $prefix = '-3 '
foreach ($candidate in 'pyw.exe', 'py.exe') {
    $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($cmd) { $python = $cmd.Source; break }
}
if (!$python) {
    $cmd = Get-Command python.exe -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*WindowsApps*' } | Select-Object -First 1
    if (!$cmd) { throw 'Python 3.9 or newer is needed (python.org installer with the py launcher).' }
    $python = $cmd.Source; $prefix = ''
}
$action = New-ScheduledTaskAction -Execute $python -Argument ($prefix + "`"$script`" `"$Project`" --apply") -WorkingDirectory $Project
$trigger = New-ScheduledTaskTrigger -Daily -At $At
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Description "Frees disk space for $Project (old agent workspaces, autosaves, staged and old builds). See .agents/skills/disk-cleanup." -Force | Out-Null
"Installed '$name': daily at $At (or at the next start if the PC was off)."
