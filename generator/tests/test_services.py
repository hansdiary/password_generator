import math
import string

import pytest

from generator import services
from generator.services import (
    AMBIGUOUS, SPECIAL, PasswordPolicy, PasswordPolicyError, generate_password, generate_passwords,
)
from generator.strength import entropy_bits, estimate_strength


@pytest.mark.parametrize("length", [8, 16, 33, 64])
def test_respecte_la_longueur(length):
    assert len(generate_password(PasswordPolicy(length=length))) == length


def test_contient_au_moins_un_caractere_de_chaque_type_choisi():
    for _ in range(200):
        password = generate_password(PasswordPolicy(length=8))
        assert any(c in string.ascii_uppercase for c in password)
        assert any(c in string.ascii_lowercase for c in password)
        assert any(c in string.digits for c in password)
        assert any(c in SPECIAL for c in password)


@pytest.mark.parametrize("option, forbidden", [
    ("uppercase", string.ascii_uppercase),
    ("lowercase", string.ascii_lowercase),
    ("digits", string.digits),
    ("special", SPECIAL),
])
def test_exclut_les_types_decoches(option, forbidden):
    policy = PasswordPolicy(length=64, **{option: False})
    for _ in range(50):
        assert not set(generate_password(policy)) & set(forbidden)


def test_un_seul_type_de_caracteres():
    password = generate_password(PasswordPolicy(length=20, uppercase=False, lowercase=False, special=False))
    assert password.isdigit()


def test_exclut_les_caracteres_ambigus():
    policy = PasswordPolicy(length=64, exclude_ambiguous=True)
    for _ in range(100):
        assert not set(generate_password(policy)) & AMBIGUOUS


def test_refuse_aucun_type_selectionne():
    with pytest.raises(PasswordPolicyError):
        generate_password(PasswordPolicy(uppercase=False, lowercase=False, digits=False, special=False))


@pytest.mark.parametrize("length", [0, 7, 65, 1000])
def test_refuse_une_longueur_hors_limites(length):
    with pytest.raises(PasswordPolicyError):
        generate_password(PasswordPolicy(length=length))


@pytest.mark.parametrize("count", [0, 21])
def test_refuse_un_nombre_hors_limites(count):
    with pytest.raises(PasswordPolicyError):
        generate_passwords(PasswordPolicy(), count)


def test_generation_multiple_et_unicite():
    passwords = generate_passwords(PasswordPolicy(length=16), 20)
    assert len(passwords) == 20
    assert len(set(passwords)) == 20


def test_pas_de_doublon_sur_un_grand_echantillon():
    sample = {generate_password(PasswordPolicy(length=12)) for _ in range(5000)}
    assert len(sample) == 5000


def test_distribution_des_caracteres_raisonnablement_uniforme():
    policy = PasswordPolicy(length=64, uppercase=False, lowercase=False, special=False)
    counts = {d: 0 for d in string.digits}
    for _ in range(500):
        for char in generate_password(policy):
            counts[char] += 1
    expected = 500 * 64 / 10
    assert all(abs(n - expected) / expected < 0.1 for n in counts.values())


def test_n_utilise_pas_le_module_random():
    source = open(services.__file__, encoding="utf-8").read()
    assert "import random" not in source
    assert "from random" not in source


def test_utilise_secrets(monkeypatch):
    calls = []
    original = services.secrets.choice
    monkeypatch.setattr(services.secrets, "choice", lambda seq: calls.append(1) or original(seq))
    generate_password(PasswordPolicy(length=10))
    assert len(calls) == 10


def test_mot_de_passe_temporaire():
    password = services.generate_temporary_password()
    assert len(password) == 32
    assert not set(password) & AMBIGUOUS


def test_entropie():
    assert entropy_bits(16, 94) == round(16 * math.log2(94), 1)
    assert entropy_bits(10, 1) == 0


@pytest.mark.parametrize("length, pool, level", [
    (8, 10, "weak"), (10, 62, "medium"), (16, 62, "strong"), (20, 90, "very_strong"),
])
def test_niveaux_de_robustesse(length, pool, level):
    assert estimate_strength(length, pool).level == level
