param(
    [string]$OutputDirectory = "reports"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$dockerCommand = Get-Command docker -ErrorAction SilentlyContinue
if ($dockerCommand) {
    $docker = $dockerCommand.Source
} else {
    $docker = Join-Path $env:LOCALAPPDATA "Programs\Docker\Docker\resources\bin\docker.exe"
    if (-not (Test-Path $docker)) {
        $docker = Join-Path $env:LOCALAPPDATA "Programs\DockerDesktop\resources\bin\docker.exe"
    }
}
if (-not (Test-Path $docker)) {
    throw "Docker CLI was not found. Start Docker Desktop and add docker to PATH."
}
if (Test-Path (Join-Path $root "docker-config")) {
    $env:DOCKER_CONFIG = (Resolve-Path (Join-Path $root "docker-config")).Path
}

function Invoke-Compose {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Arguments)
    & $docker compose @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "docker compose $($Arguments -join ' ') failed with exit code $LASTEXITCODE"
    }
}

function Wait-Endpoint {
    param([string]$Url, [int]$TimeoutSeconds = 45)
    $watch = [Diagnostics.Stopwatch]::StartNew()
    while ($watch.Elapsed.TotalSeconds -lt $TimeoutSeconds) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 $Url
            if ($response.StatusCode -eq 200) {
                return [math]::Round($watch.Elapsed.TotalSeconds, 3)
            }
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }
    throw "Timed out waiting for $Url"
}

$results = [ordered]@{
    generated_at = (Get-Date).ToString("yyyy-MM-ddTHH:mm:sszzz")
    scope = "local Docker Compose recovery drill"
    api_uid = $null
    web_uid = $null
    api_restart_recovery_seconds = $null
    postgres_outage_detected = $false
    postgres_recovery_seconds = $null
    worker_restart_recovery_seconds = $null
    passed = $false
}

try {
    Write-Host "[drill] Checking baseline health"
    try {
        Wait-Endpoint "http://127.0.0.1:8000/api/v1/health/ready" 5 | Out-Null
    } catch {
        Invoke-Compose up -d
        Wait-Endpoint "http://127.0.0.1:8000/api/v1/health/ready" | Out-Null
    }
    $results.api_uid = ((& $docker compose exec -T api id -u) | Out-String).Trim()
    $results.web_uid = ((& $docker compose exec -T web id -u) | Out-String).Trim()

    Write-Host "[drill] Restarting API"
    $watch = [Diagnostics.Stopwatch]::StartNew()
    Invoke-Compose restart api
    Wait-Endpoint "http://127.0.0.1:8000/api/v1/health/ready" | Out-Null
    $results.api_restart_recovery_seconds = [math]::Round($watch.Elapsed.TotalSeconds, 3)

    Write-Host "[drill] Interrupting PostgreSQL"
    Invoke-Compose stop postgres
    Start-Sleep -Seconds 2
    try {
        Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 "http://127.0.0.1:8000/api/v1/health/ready" | Out-Null
    } catch {
        $results.postgres_outage_detected = $true
    }
    $watch.Restart()
    Write-Host "[drill] Restoring PostgreSQL"
    Invoke-Compose start postgres
    Wait-Endpoint "http://127.0.0.1:8000/api/v1/health/ready" | Out-Null
    $results.postgres_recovery_seconds = [math]::Round($watch.Elapsed.TotalSeconds, 3)

    $watch.Restart()
    Write-Host "[drill] Restarting worker"
    Invoke-Compose restart worker
    for ($attempt = 0; $attempt -lt 45; $attempt++) {
        $status = (& $docker inspect --format "{{.State.Health.Status}}" sentinelops-agent-worker-1 2>$null)
        if ($status -eq "healthy") { break }
        Start-Sleep -Seconds 1
    }
    if ($status -ne "healthy") { throw "Worker did not return to healthy state" }
    $results.worker_restart_recovery_seconds = [math]::Round($watch.Elapsed.TotalSeconds, 3)
    $results.passed = (
        $results.api_uid -ne "0" -and
        $results.web_uid -ne "0" -and
        $results.postgres_outage_detected
    )
} finally {
    Write-Host "[drill] Ensuring all mutable services are started"
    Invoke-Compose start postgres redis api worker web
}

$output = Join-Path $root $OutputDirectory
New-Item -ItemType Directory -Force $output | Out-Null
$jsonPath = Join-Path $output "sprint4-drill.json"
$mdPath = Join-Path $output "sprint4-drill.md"
$results | ConvertTo-Json | Set-Content -Encoding utf8 $jsonPath
$markdown = @(
    "# SentinelOps Sprint 4 Local Recovery Drill",
    "",
    "- Status: $(if ($results.passed) { 'PASS' } else { 'FAIL' })",
    "- Generated at: $($results.generated_at)",
    "- API container UID: $($results.api_uid)",
    "- Web container UID: $($results.web_uid)",
    "- API restart recovery: $($results.api_restart_recovery_seconds) s",
    "- PostgreSQL outage detected by readiness probe: $($results.postgres_outage_detected)",
    "- PostgreSQL recovery: $($results.postgres_recovery_seconds) s",
    "- Worker restart recovery: $($results.worker_restart_recovery_seconds) s",
    "",
    "This report covers local Docker Desktop only and is not a public production SLA. Database backup restore and image rollback remain part of the deferred S4-05 production deployment."
)
($markdown -join [Environment]::NewLine) | Set-Content -Encoding utf8 $mdPath

if (-not $results.passed) { exit 1 }
