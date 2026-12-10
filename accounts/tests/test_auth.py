import logging

from django.urls import reverse

from conftest import STRONG_PASSWORD
from core.logging_filters import scrub

LOGIN = reverse("auth-login")
ME = reverse("auth-me")


def login(client, email, password):
    return client.post(LOGIN, {"email": email, "password": password}, format="json")


def test_connexion_reussie(api_client, employee):
    response = login(api_client, "EMPLOYE@example.com", STRONG_PASSWORD)
    assert response.status_code == 200
    assert response.data["email"] == "employe@example.com"
    assert "password" not in response.data
    assert api_client.get(ME).status_code == 200


def test_message_identique_email_inconnu_ou_mauvais_mot_de_passe(api_client, employee):
    wrong = login(api_client, "employe@example.com", "mauvais")
    unknown = login(api_client, "inconnu@example.com", "mauvais")
    assert wrong.status_code == unknown.status_code == 400
    assert wrong.data == unknown.data


def test_compte_en_attente_ne_peut_pas_se_connecter(api_client, make_user):
    make_user(email="attente@example.com", active=False)
    assert login(api_client, "attente@example.com", STRONG_PASSWORD).status_code == 400


def test_compte_desactive_perd_sa_session(api_client, employee):
    login(api_client, "employe@example.com", STRONG_PASSWORD)
    employee.is_active = False
    employee.save()
    assert api_client.get(ME).status_code in (401, 403)


def test_verrouillage_apres_echecs_repetes(api_client, employee):
    for _ in range(5):
        login(api_client, "employe@example.com", "mauvais")
    response = login(api_client, "employe@example.com", STRONG_PASSWORD)
    assert response.status_code == 429
    assert response.data["code"] == "locked_out"


def test_limite_de_debit_sur_la_connexion(api_client, db, monkeypatch):
    from core.throttling import LoginThrottle
    monkeypatch.setattr(LoginThrottle, "THROTTLE_RATES", {"login": "3/min"})
    codes = [login(api_client, f"x{i}@example.com", "x").status_code for i in range(4)]
    assert codes[-1] == 429


def test_csrf_exige_pour_la_connexion(employee):
    from rest_framework.test import APIClient
    client = APIClient(enforce_csrf_checks=True)
    assert login(client, "employe@example.com", STRONG_PASSWORD).status_code == 403


def test_deconnexion(api_client, employee):
    login(api_client, "employe@example.com", STRONG_PASSWORD)
    assert api_client.post(reverse("auth-logout")).status_code == 204
    assert api_client.get(ME).status_code in (401, 403)


def test_documentation_reservee_aux_administrateurs(client_for, api_client, employee, admin):
    assert api_client.get(reverse("schema")).status_code in (401, 403)
    assert client_for(employee).get(reverse("schema")).status_code == 403
    assert client_for(admin).get(reverse("schema")).status_code == 200


def test_en_tetes_de_securite(api_client, db):
    response = api_client.get(reverse("auth-csrf"))
    assert "default-src 'self'" in response["Content-Security-Policy"]
    assert response["Cache-Control"] == "no-store"
    assert response["X-Content-Type-Options"] == "nosniff"


def test_filtre_de_journalisation_masque_les_secrets(caplog):
    from core.logging_filters import SensitiveDataFilter
    logger = logging.getLogger("test.sensitive")
    logger.addFilter(SensitiveDataFilter())
    with caplog.at_level(logging.INFO, logger="test.sensitive"):
        logger.info("payload password=%s url=%s", "S3cret!", "https://x/set-password/#token=abc123")
    assert "S3cret!" not in caplog.text
    assert "abc123" not in caplog.text
    assert scrub('{"token": "zzz"}') == '{"token": "[MASQUÉ]"}'
