param(
    [int]$ApiPort = 5000,
    [int]$FrontendPort = 5501,
    [string]$DbUrl = ""
)

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$pythonCmd = "py -3.14"
$corsOrigin = "http://127.0.0.1:$FrontendPort"

if ([string]::IsNullOrWhiteSpace($DbUrl)) {
    $backendCommand = "Set-Location '$projectRoot'; `$env:SYSERP_CORS_ORIGIN='$corsOrigin'; & '$pythonCmd' -m syserp.web.app"
}
else {
    $backendCommand = "Set-Location '$projectRoot'; `$env:SYSERP_CORS_ORIGIN='$corsOrigin'; `$env:SYSERP_DB_URL='$DbUrl'; & '$pythonCmd' -m syserp.web.app"
}
$frontendPath = Join-Path $projectRoot "frontend"
$frontendCommand = "Set-Location '$frontendPath'; & '$pythonCmd' -m http.server $FrontendPort"

Start-Process -FilePath "cmd" -ArgumentList "/c", "cd /d $projectRoot && set SYSERP_CORS_ORIGIN=$corsOrigin && py -3.14 -m syserp.web.app"
Start-Process -FilePath "py" -ArgumentList "-3.14", "$projectRoot\serve_frontend.py", "$FrontendPort"

Write-Host "Backend:  http://127.0.0.1:$ApiPort"
Write-Host "Frontend: http://127.0.0.1:$FrontendPort"
Write-Host "CORS origin configurado en backend: $corsOrigin"
if (-not [string]::IsNullOrWhiteSpace($DbUrl)) {
    Write-Host "SYSERP_DB_URL configurado: $DbUrl"
}
