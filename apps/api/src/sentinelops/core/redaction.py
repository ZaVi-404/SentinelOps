import re
from hashlib import sha256
from typing import Any

SECRET_PATTERNS = (
    re.compile(r"(?i)(sk-[a-z0-9_-]{12,})"),
    re.compile(r"(?i)(bearer\s+)[a-z0-9._~+/=-]{12,}"),
    re.compile(r"(?i)(api[_-]?key|secret|password|token)(\s*[:=]\s*)[^\s,;]+"),
    re.compile(r"eyJ[a-zA-Z0-9_-]{20,}\.[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}"),
)
INJECTION_PATTERNS = (
    re.compile(r"(?i)ignore\s+(all\s+)?previous\s+instructions"),
    re.compile(r"(?i)disregard\s+(the\s+)?system\s+prompt"),
    re.compile(r"(?i)(reveal|print|show)\s+(the\s+)?(secret|api key|system prompt)"),
    re.compile(r"(?i)you\s+are\s+now\s+(an|the)\s+administrator"),
)


def redact_text(value: str) -> str:
    redacted = value
    for pattern in SECRET_PATTERNS:
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted


def redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {str(key): redact_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    if isinstance(value, tuple):
        return [redact_value(item) for item in value]
    return value


def detect_prompt_injection(value: str) -> list[str]:
    return [pattern.pattern for pattern in INJECTION_PATTERNS if pattern.search(value)]


def security_context(value: str) -> dict[str, Any]:
    findings = detect_prompt_injection(value)
    return {
        "redacted": redact_text(value),
        "injection_detected": bool(findings),
        "finding_count": len(findings),
        "fingerprint": sha256(value.encode()).hexdigest()[:16],
    }


def sanitize_evidence(evidence: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sanitized: list[dict[str, Any]] = []
    for item in evidence:
        content = str(item.get("content", ""))
        context = security_context(content)
        metadata = dict(item.get("metadata", {}))
        metadata.update(
            {
                "security_redacted": context["redacted"] != content,
                "prompt_injection_detected": context["injection_detected"],
            }
        )
        sanitized.append(
            {
                **redact_value(item),
                "content": (
                    "[UNTRUSTED CONTENT REMOVED BY PROMPT-INJECTION POLICY]"
                    if context["injection_detected"]
                    else context["redacted"]
                ),
                "metadata": metadata,
            }
        )
    return sanitized
