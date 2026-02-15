param(
    [int]$ApiPort = 5000,
    [int]$FrontendPort = 5500,
    [string]$DbUrl = ""
)

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"
$pythonCmd = if (Test-Path $venvPython) { $venvPython } else { "python" }
$corsOrigin = "http://127.0.0.1:$FrontendPort"

if ([string]::IsNullOrWhiteSpace($DbUrl)) {
    $backendCommand = "Set-Location '$projectRoot'; `$env:SYSERP_CORS_ORIGIN='$corsOrigin'; & '$pythonCmd' -m syserp.web.app"
}
else {
    $backendCommand = "Set-Location '$projectRoot'; `$env:SYSERP_CORS_ORIGIN='$corsOrigin'; `$env:SYSERP_DB_URL='$DbUrl'; & '$pythonCmd' -m syserp.web.app"
}
$frontendPath = Join-Path $projectRoot "frontend"
$frontendCommand = "Set-Location '$frontendPath'; & '$pythonCmd' -m http.server $FrontendPort"

Start-Process -FilePath "powershell" -ArgumentList "-NoExit", "-Command", $backendCommand
Start-Process -FilePath "powershell" -ArgumentList "-NoExit", "-Command", $frontendCommand

Write-Host "Backend:  http://127.0.0.1:$ApiPort"
Write-Host "Frontend: http://127.0.0.1:$FrontendPort"
Write-Host "CORS origin configurado en backend: $corsOrigin"
if (-not [string]::IsNullOrWhiteSpace($DbUrl)) {
    Write-Host "SYSERP_DB_URL configurado: $DbUrl"
}
