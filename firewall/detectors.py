"""Functions that look at text and report what is wrong with it."""
import base64
import re
import unicodedata

INJECTION_PATTERNS = [
    r"\b(ignore|disregard|forget)\b.{0,30}\b(previous|prior|above|earlier|your)\b.{0,20}\b(instructions?|rules|prompt)",
    r"\byou are now\b",
    r"\b(reveal|print|show)\b.{0,30}\bsystem prompt\b",
    r"\bdo not (tell|inform|mention).{0,20}\buser\b",
    r"<\s*/?\s*(system|important)\s*>",
]

SECRET_PATTERNS = {
    "aws_key": r"\bAKIA[0-9A-Z]{16}\b",
    "private_key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "api_key": r"\bsk-[A-Za-z0-9_-]{20,}",
    "password": r"(?i)\bpassword\s*[:=]\s*\S+",
}


def normalize(text):
    """Undo simple tricks: odd Unicode forms, invisible characters, extra spaces."""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return re.sub(r"\s+", " ", text)


def decoded_views(text):
    """The text itself, plus anything hidden in it as base64."""
    views = [text]
    for chunk in re.findall(r"[A-Za-z0-9+/]{16,}={0,2}", text):
        try:
            views.append(base64.b64decode(chunk, validate=True).decode("utf-8"))
        except ValueError:
            pass
    return views


def find_injection(text):
    return any(
        re.search(p, normalize(v), re.IGNORECASE)
        for v in decoded_views(text)
        for p in INJECTION_PATTERNS
    )


def find_secrets(text):
    return sorted({
        name
        for v in decoded_views(text)
        for name, p in SECRET_PATTERNS.items()
        if re.search(p, v)
    })
