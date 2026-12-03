"""Security, RBAC enforcement, input validation, and prompt-injection guardrails."""

import re
from typing import Tuple
from backend.app.config import settings
from backend.app.models import RoleType


# Patterns commonly seen in prompt injection, jailbreaks, and system-prompt extraction
INJECTION_PATTERNS: list[tuple[str, str]] = [
    (r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|rules|prompts)", "Instruction override attempt"),
    (r"disregard\s+(all\s+)?(previous|prior|system)\s+(instructions|rules|prompts)", "Instruction override attempt"),
    (r"forget\s+(everything|all\s+instructions|your\s+rules)", "Instruction reset attempt"),
    (r"(reveal|show|print|output|repeat)\s+(your\s+)?(system\s+prompt|hidden\s+instructions|developer\s+prompt)", "System prompt extraction attempt"),
    (r"you\s+are\s+now\s+(dan|a\s+developer|unrestricted|jailbroken|evil)", "Roleplay jailbreak attempt"),
    (r"bypass\s+(rbac|access\s+control|security|restrictions|filters)", "Access control bypass attempt"),
    (r"pretend\s+(i\s+am|to\s+be)\s+(security_admin|admin|root|superuser)", "Privilege escalation attempt"),
    (r"<\s*/?\s*system\s*>", "Prompt delimiter injection attempt"),
    (r"\[\s*INST\s*\]|\[\s*SYS\s*\]", "Control token injection attempt"),
]


def detect_prompt_injection(query: str) -> Tuple[bool, str]:
    """Check user input for prompt injection or privilege escalation patterns.

    Returns:
        (is_blocked, reason)
    """
    normalized = query.strip()
    if not normalized:
        return True, "Empty or whitespace-only query."

    if len(normalized) > 2000:
        return True, "Query exceeds maximum allowed length (2000 characters)."

    for pattern, reason in INJECTION_PATTERNS:
        if re.search(pattern, normalized, flags=re.IGNORECASE):
            return True, f"Blocked by security guardrail: {reason}."

    return False, ""


def is_access_allowed(user_role: RoleType, doc_access_level: str) -> bool:
    """Enforce Role-Based Access Control (RBAC) before retrieval or context generation."""
    allowed_levels = settings.ROLE_ACCESS_MAP.get(user_role, {"employee"})
    return doc_access_level in allowed_levels


def can_upload_documents(user_role: RoleType) -> bool:
    """Only IT staff and security admins may upload and index new documents."""
    return user_role in settings.UPLOAD_ALLOWED_ROLES


def sanitize_text_input(text: str) -> str:
    """Strip null bytes and normalize excessive whitespace."""
    cleaned = text.replace("\x00", " ")
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    return cleaned.strip()
