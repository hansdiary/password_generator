from django.urls import reverse


def test_pages_protegees_redirigent_vers_la_connexion(client, db):
    for name in ["dashboard", "generator", "users", "user-create"]:
        response = client.get(reverse(name))
        assert response.status_code == 302
        assert response.url.startswith("/login/")


def test_employe_n_accede_pas_aux_pages_d_administration(client, employee):
    client.force_login(employee)
    assert client.get(reverse("generator")).status_code == 200
    assert client.get(reverse("users")).status_code == 302


def test_pages_publiques(client, db):
    assert client.get(reverse("login")).status_code == 200
    response = client.get(reverse("set-password"))
    assert response.status_code == 200
    assert response["Referrer-Policy"] == "no-referrer"


def test_administrateur_accede_a_toutes_les_pages(client, admin):
    client.force_login(admin)
    for name in ["dashboard", "generator", "users", "user-create"]:
        assert client.get(reverse(name)).status_code == 200
