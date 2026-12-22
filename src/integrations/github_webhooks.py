import hmac
import hashlib
from typing import Any


def verify_signature(payload: bytes, signature: str | None, secret: str) -> bool:
    if not signature or not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def parse_push_event(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "repository": payload.get("repository", {}).get("full_name"),
        "ref": payload.get("ref"),
        "head_commit": payload.get("head_commit", {}),
        "commits": payload.get("commits", []),
    }
