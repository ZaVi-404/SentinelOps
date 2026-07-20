from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.security
def test_runtime_containers_are_non_root_and_hardened() -> None:
    backend = (ROOT / "infra/docker/backend.Dockerfile").read_text(encoding="utf-8")
    web = (ROOT / "apps/web/Dockerfile").read_text(encoding="utf-8")
    compose = (ROOT / "compose.yml").read_text(encoding="utf-8")

    assert "FROM python:3.12-slim AS builder" in backend
    assert "FROM python:3.12-slim AS runtime" in backend
    assert "USER appuser" in backend
    assert "nginx-unprivileged" in web
    assert "USER 101" in web
    assert compose.count("no-new-privileges:true") >= 2
    assert "read_only: true" in compose
    assert "cap_drop:" in compose
    assert 'max-size: "10m"' in compose


@pytest.mark.security
def test_web_proxy_has_security_headers_and_no_server_version() -> None:
    config = (ROOT / "infra/nginx/sentinelops.conf").read_text(encoding="utf-8")

    for header in (
        "Content-Security-Policy",
        "Referrer-Policy",
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Permissions-Policy",
    ):
        assert f"add_header {header}" in config
    assert "server_tokens off" in config
