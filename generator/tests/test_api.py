import string

import pytest
from django.urls import reverse

URL = reverse("generate-passwords")


def test_authentification_requise(api_client, db):
    response = api_client.post(URL, {}, format="json")
    assert response.status_code in (401, 403)


def test_genere_avec_les_valeurs_par_defaut(client_for, employee):
    response = client_for(employee).post(URL, {}, format="json")
    assert response.status_code == 200
    assert len(response.data["passwords"]) == 1
    assert len(response.data["passwords"][0]) == 16
    assert response.data["strength"]["level"] in {"weak", "medium", "strong", "very_strong"}
    assert response["Cache-Control"] == "no-store"


def test_respecte_les_criteres(client_for, employee):
    payload = {"length": 24, "uppercase": False, "special": False, "count": 5}
    response = client_for(employee).post(URL, payload, format="json")
    assert response.status_code == 200
    assert len(response.data["passwords"]) == 5
    for password in response.data["passwords"]:
        assert len(password) == 24
        assert set(password) <= set(string.ascii_lowercase + string.digits)
    assert response.data["pool_size"] == 36


@pytest.mark.parametrize("payload", [
    {"length": 7}, {"length": 65}, {"count": 0}, {"count": 21}, {"length": "abc"},
    {"uppercase": False, "lowercase": False, "digits": False, "special": False},
])
def test_rejette_les_donnees_invalides(client_for, employee, payload):
    response = client_for(employee).post(URL, payload, format="json")
    assert response.status_code == 400
    assert response.data["code"] == "invalid"


def test_limite_de_debit(client_for, employee, monkeypatch):
    from core.throttling import GeneratorThrottle
    monkeypatch.setattr(GeneratorThrottle, "THROTTLE_RATES", {"generator": "2/min"})
    client = client_for(employee)
    assert client.post(URL, {}, format="json").status_code == 200
    assert client.post(URL, {}, format="json").status_code == 200
    assert client.post(URL, {}, format="json").status_code == 429
