import re


CPF_PATTERN = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
CARD_PAN_PATTERN = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
SECRET_KV_PATTERN = re.compile(
    r"(?i)(senha|password|token|api[_-]?key|chave[_-]?privada|secret|authorization)\s*[:=]\s*([^\s,;\"']+)"
)
NFE_KEY_PATTERN = re.compile(r"\b\d{44}\b")


def sanitize_lgpd_text(raw_text: str, max_chars: int = 3000) -> str:
    """Mask sensitive personal, fiscal, and credential data before AI processing or storage."""
    if not raw_text:
        return ""
    cleaned = raw_text[:max_chars]
    cleaned = SECRET_KV_PATTERN.sub(r"\1=[REDACTED]", cleaned)
    cleaned = NFE_KEY_PATTERN.sub(lambda m: f"{m.group(0)[:6]}...{m.group(0)[-4:]}[CHAVE_MASCARADA]", cleaned)
    cleaned = CPF_PATTERN.sub("***.***.***-**", cleaned)
    cleaned = CARD_PAN_PATTERN.sub("[CARTAO_MASCARADO]", cleaned)
    return cleaned
