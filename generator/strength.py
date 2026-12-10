"""Estimation de robustesse par l'entropie.

Pour un mot de passe tiré uniformément au hasard, l'entropie vaut
longueur × log2(taille de l'alphabet). Cette mesure n'a de sens que pour des
mots de passe générés aléatoirement, pas pour ceux choisis par un humain.
"""
import math
from dataclasses import asdict, dataclass

LEVELS = [
    # (seuil minimal en bits, code, libellé, score 1-4)
    (110, "very_strong", "Très fort", 4),
    (80, "strong", "Fort", 3),
    (50, "medium", "Moyen", 2),
    (0, "weak", "Faible", 1),
]


@dataclass(frozen=True)
class Strength:
    entropy_bits: float
    level: str
    label: str
    score: int

    def as_dict(self) -> dict:
        return asdict(self)


def entropy_bits(length: int, pool_size: int) -> float:
    if length <= 0 or pool_size <= 1:
        return 0.0
    return round(length * math.log2(pool_size), 1)


def estimate_strength(length: int, pool_size: int) -> Strength:
    bits = entropy_bits(length, pool_size)
    for threshold, level, label, score in LEVELS:
        if bits >= threshold:
            return Strength(bits, level, label, score)
    raise AssertionError("unreachable")  # pragma: no cover
