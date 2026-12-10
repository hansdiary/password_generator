"""Génération cryptographiquement sûre de mots de passe.

Python pur, sans dépendance à Django : uniquement le module `secrets`.
Le module `random` n'est volontairement jamais importé.
"""
import secrets
import string
from dataclasses import dataclass

MIN_LENGTH = 8
MAX_LENGTH = 64
MAX_COUNT = 20

UPPERCASE = string.ascii_uppercase
LOWERCASE = string.ascii_lowercase
DIGITS = string.digits
# Symboles sans guillemets, antislash ni espace : ils posent problème dans
# les formulaires, les shells et certains fichiers de configuration.
SPECIAL = "!#$%&()*+,-./:;<=>?@[]^_{|}~"
AMBIGUOUS = frozenset("O0Il1|")

_rng = secrets.SystemRandom()


class PasswordPolicyError(ValueError):
    """Configuration de génération invalide."""


@dataclass(frozen=True)
class PasswordPolicy:
    length: int = 16
    uppercase: bool = True
    lowercase: bool = True
    digits: bool = True
    special: bool = True
    exclude_ambiguous: bool = False

    def charsets(self) -> list[str]:
        selected = [
            charset
            for enabled, charset in (
                (self.uppercase, UPPERCASE),
                (self.lowercase, LOWERCASE),
                (self.digits, DIGITS),
                (self.special, SPECIAL),
            )
            if enabled
        ]
        if self.exclude_ambiguous:
            selected = ["".join(c for c in charset if c not in AMBIGUOUS) for charset in selected]
        return selected

    def validate(self) -> None:
        if not MIN_LENGTH <= self.length <= MAX_LENGTH:
            raise PasswordPolicyError(f"La longueur doit être comprise entre {MIN_LENGTH} et {MAX_LENGTH}.")
        charsets = self.charsets()
        if not charsets:
            raise PasswordPolicyError("Sélectionnez au moins un type de caractères.")
        if len(charsets) > self.length:
            raise PasswordPolicyError("La longueur est trop courte pour les types de caractères choisis.")

    @property
    def alphabet(self) -> str:
        return "".join(self.charsets())


def generate_password(policy: PasswordPolicy) -> str:
    """Génère un mot de passe contenant au moins un caractère de chaque type choisi."""
    policy.validate()
    charsets = policy.charsets()
    alphabet = policy.alphabet

    chars = [secrets.choice(charset) for charset in charsets]
    chars += [secrets.choice(alphabet) for _ in range(policy.length - len(chars))]
    _rng.shuffle(chars)  # les caractères garantis ne restent pas en tête
    return "".join(chars)


def generate_passwords(policy: PasswordPolicy, count: int = 1) -> list[str]:
    if not 1 <= count <= MAX_COUNT:
        raise PasswordPolicyError(f"Le nombre de mots de passe doit être compris entre 1 et {MAX_COUNT}.")
    return [generate_password(policy) for _ in range(count)]


def generate_temporary_password() -> str:
    """Mot de passe temporaire de compte : 32 caractères, tous types confondus."""
    return generate_password(PasswordPolicy(length=32, exclude_ambiguous=True))
