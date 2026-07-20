$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:UV_CACHE_DIR = Join-Path $root ".uv-cache"

uv run ruff check .
uv run ruff format --check .
uv run mypy apps/api/src apps/worker/src packages/ops-simulator/src
uv run pytest -m "not e2e" --cov
Push-Location apps/web
npm run lint
npm run test
npm run build
Pop-Location
