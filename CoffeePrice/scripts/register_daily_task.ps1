param(
    [string]$DailyAt = "08:00PM"
)

$ErrorActionPreference = "Stop"
$taskName = "CoffeePrice Daily Coffee Board Update"
$runnerPath = Join-Path $PSScriptRoot "run_daily_update.ps1"
$powerShellPath = (Get-Command powershell.exe -ErrorAction Stop).Source
$runTime = [DateTime]::ParseExact(
    $DailyAt,
    "hh:mmtt",
    [System.Globalization.CultureInfo]::InvariantCulture
)

$actionArguments = "-NoProfile -ExecutionPolicy Bypass -File `"$runnerPath`""
$action = New-ScheduledTaskAction -Execute $powerShellPath -Argument $actionArguments
$trigger = New-ScheduledTaskTrigger -Daily -At $runTime
$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
$principal = New-ScheduledTaskPrincipal `
    -UserId ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) `
    -LogonType Interactive `
    -RunLevel Limited

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Principal $principal `
    -Description "Downloads the latest Coffee Board report, updates MySQL, and rebuilds monthly CSV snapshots." `
    -Force | Out-Null

Write-Output "Scheduled '$taskName' daily at $($runTime.ToString('h:mm tt'))."
Write-Output "The task runs as the current Windows user when logged in and starts late if the computer missed its scheduled time."
