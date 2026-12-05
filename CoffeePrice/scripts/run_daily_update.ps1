$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonCandidates = @(
    (Join-Path $projectRoot "venv\Scripts\python.exe"),
    (Join-Path $projectRoot ".venv\Scripts\python.exe"),
    (Join-Path $projectRoot "..\venv\Scripts\python.exe"),
    (Join-Path $projectRoot "..\.venv\Scripts\python.exe")
)
$pythonPath = $pythonCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $pythonPath) {
    $pythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($pythonCommand) { $pythonPath = $pythonCommand.Source }
}
if (-not $pythonPath) {
    throw "Python was not found. Install the project requirements and ensure python.exe is available."
}

$logDirectory = Join-Path $projectRoot "logs"
New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
$logPath = Join-Path $logDirectory "coffee_board_daily.log"
$scriptPath = Join-Path $PSScriptRoot "import_coffee_board_pdf.py"

Push-Location $projectRoot
try {
    "`r`n===== Coffee Board import started $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') =====" |
        Out-File -FilePath $logPath -Append -Encoding utf8
    & $pythonPath $scriptPath *>&1 | Tee-Object -FilePath $logPath -Append
    $pythonExitCode = $LASTEXITCODE
    if ($pythonExitCode -ne 0) {
        throw "Coffee Board import failed with exit code $pythonExitCode. Check $logPath."
    }
} finally {
    Pop-Location
}
