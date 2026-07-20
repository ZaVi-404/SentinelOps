$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:UV_CACHE_DIR = Join-Path $root ".uv-cache"

Write-Host "Starting SentinelOps dependencies and services..." -ForegroundColor Cyan
docker compose up --build
