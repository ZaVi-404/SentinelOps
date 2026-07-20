$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
$env:SENTINELOPS_LLM_MODE = "fake"
$env:SENTINELOPS_TOOL_TRANSPORT = "inprocess"
$env:SENTINELOPS_AUTH_ENABLED = "false"
$env:SENTINELOPS_TIMEZONE = "Asia/Shanghai"
$env:SENTINELOPS_DATABASE_URL = "sqlite+aiosqlite:///./data/e2e-$PID.db"
$env:SENTINELOPS_CHECKPOINT_DATABASE_URL = "./data/e2e-checkpoints-$PID.db"
$api = Start-Process -FilePath $python -ArgumentList @(
    "-m", "uvicorn", "sentinelops.main:app", "--host", "127.0.0.1", "--port", "8000"
) -WorkingDirectory $root -WindowStyle Hidden -PassThru
$web = Start-Process -FilePath "node.exe" -ArgumentList @(
    "node_modules/vite/bin/vite.js", "--host", "127.0.0.1", "--port", "5173"
) -WorkingDirectory (Join-Path $root "apps/web") -WindowStyle Hidden -PassThru
try {
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        try {
            Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:8000/api/v1/health/live" | Out-Null
            Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:5173" | Out-Null
            break
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }
    $env:PLAYWRIGHT_SKIP_WEBSERVER = "1"
    Push-Location (Join-Path $root "apps/web")
    & npx playwright test
    $exitCode = $LASTEXITCODE
    if ($exitCode -eq 0) {
        & node scripts/visual-check.mjs
        $exitCode = $LASTEXITCODE
    }
    Pop-Location
    exit $exitCode
} finally {
    Stop-Process -Id $web.Id -Force -ErrorAction SilentlyContinue
    Stop-Process -Id $api.Id -Force -ErrorAction SilentlyContinue
}
