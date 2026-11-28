from pathlib import Path
import re


CPF_PATTERN = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
CARD_PAN_PATTERN = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
SECRET_KV_PATTERN = re.compile(
    r"(?i)(senha|password|token|api[_-]?key|chave[_-]?privada|secret|authorization)\s*[:=]\s*([^\s,;\"']+)"
)
NFE_KEY_PATTERN = re.compile(r"\b\d{44}\b")


def sanitize_log_text(raw: str, max_chars: int = 3000) -> str:
    if not raw:
        return ""
    cleaned = raw[:max_chars]
    cleaned = SECRET_KV_PATTERN.sub(r"\1=[REDACTED]", cleaned)
    cleaned = NFE_KEY_PATTERN.sub(lambda m: f"{m.group(0)[:6]}...{m.group(0)[-4:]}[CHAVE_MASCARADA]", cleaned)
    cleaned = CPF_PATTERN.sub("***.***.***-**", cleaned)
    cleaned = CARD_PAN_PATTERN.sub("[CARTAO_MASCARADO]", cleaned)
    return cleaned


def read_sanitized_log_tail(file_path: str, max_lines: int = 30, simulate: bool = False) -> str:
    path = Path(file_path)
    if path.exists():
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-max_lines:]
        return sanitize_log_text("\n".join(lines))
    if simulate:
        sample = (
            "2026-11-28 09:58:10 [INFO] Concentrador Horustech 192.168.1.50 conectado (12 bicos).\n"
            "2026-11-28 09:59:02 [INFO] NFC-e autorizada SEFAZ-CE Chave=23261112345678000199650010000099881000998877 CPF=111.222.333-44"
        )
        return sanitize_log_text(sample)
    return ""
