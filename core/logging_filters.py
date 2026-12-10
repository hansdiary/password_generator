"""Filtre de journalisation qui masque mots de passe, tokens et secrets.

C'est un filet de sécurité : le code ne doit de toute façon jamais
journaliser ces valeurs.
"""
import logging
import re

_SENSITIVE_KEYS = r"(password|passwd|pwd|token|secret|authorization|cookie|sessionid|csrftoken)"
_PATTERNS = [
    # clé=valeur, clé: valeur, "clé": "valeur"
    re.compile(rf"(?i)([\"']?{_SENSITIVE_KEYS}[\"']?\s*[:=]\s*[\"']?)([^\"'\s,&}}]+)"),
    # fragment ou paramètre d'URL d'invitation
    re.compile(r"(?i)(#token=|[?&]token=)([^\s&\"']+)"),
]
_MASK = "[MASQUÉ]"


def scrub(text: str) -> str:
    for pattern in _PATTERNS:
        text = pattern.sub(lambda m: f"{m.group(1)}{_MASK}", text)
    return text


class SensitiveDataFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:  # pragma: no cover - message mal formé
            return True
        cleaned = scrub(message)
        if cleaned != message:
            record.msg = cleaned
            record.args = ()
        return True
