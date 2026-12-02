"""Short code generation and alias validation."""
import re
import secrets
import string

ALPHABET = string.ascii_letters + string.digits  # base62
CODE_LENGTH = 7
ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]{3,32}$")

# Words that must never become short codes (they clash with real routes).
RESERVED = {
    "api", "docs", "redoc", "openapi", "health", "admin", "login", "logout",
    "register", "static", "assets", "favicon", "robots", "qr", "me", "app",
}


def generate_code(length: int = CODE_LENGTH) -> str:
    """Random code from a cryptographically secure source (not guessable in order).
    62^7 = about 3.5 trillion possibilities."""
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def validate_alias(alias: str) -> str:
    if not ALIAS_RE.match(alias):
        raise ValueError("Alias must be 3-32 characters: letters, numbers, - and _")
    if alias.lower() in RESERVED:
        raise ValueError("This alias is reserved")
    return alias
