import pytest
from django.core import mail
from django.urls import reverse

from accounts.constants import RoleCode
from accounts.models import InvitationToken, User

LIST_URL = reverse("user-list")


def payload(**overrides):
    data = {"full_name": "Jean Rakoto", "email": "jean@example.com", "role": RoleCode.EMPLOYEE}
    data.update(overrides)
    return data


@pytest.fixture
def create(client_for, django_capture_on_commit_callbacks):
    def _create(actor, **overrides):
        with django_capture_on_commit_callbacks(execute=True):
            return client_for(actor).post(LIST_URL, payload(**overrides), format="json")
    return _create


def test_administrateur_cree_un_employe(create, admin):
    response = create(admin)
    assert response.status_code == 201
    user = User.objects.get(email="jean@example.com")
    assert user.role.code == RoleCode.EMPLOYEE
    assert user.created_by == admin
    assert user.is_active is False
    assert user.status == "pending"


def test_le_mot_de_passe_temporaire_est_hache_et_jamais_expose(create, admin):
    response = create(admin)
    user = User.objects.get(email="jean@example.com")
    assert user.password.startswith("argon2")
    assert user.has_usable_password()
    body = response.content.decode()
    assert "password" not in body
    assert user.password not in body


def test_un_email_d_invitation_est_envoye(create, admin):
    create(admin)
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == ["jean@example.com"]
    assert "https://app.test/set-password/#token=" in message.body


def test_email_normalise_en_minuscules(create, admin):
    create(admin, email="  Jean@Example.COM ")
    assert User.objects.filter(email="jean@example.com").exists()


def test_email_en_double_refuse_quelle_que_soit_la_casse(create, admin):
    assert create(admin).status_code == 201
    response = create(admin, email="JEAN@example.com")
    assert response.status_code == 400
    assert "email" in response.data["fields"]
    assert User.objects.filter(email__iexact="jean@example.com").count() == 1


def test_role_inexistant_refuse(create, admin):
    response = create(admin, role="PDG")
    assert response.status_code == 400
    assert "role" in response.data["fields"]


@pytest.mark.parametrize("field, value", [("email", "pas-un-email"), ("full_name", ""), ("full_name", "x" * 151)])
def test_donnees_invalides_refusees(create, admin, field, value):
    assert create(admin, **{field: value}).status_code == 400


def test_administrateur_ne_peut_pas_creer_de_super_admin(create, admin):
    response = create(admin, role=RoleCode.SUPER_ADMIN)
    assert response.status_code == 403
    assert not User.objects.filter(email="jean@example.com").exists()
    assert len(mail.outbox) == 0


def test_super_admin_peut_creer_un_super_admin(create, super_admin):
    assert create(super_admin, role=RoleCode.SUPER_ADMIN).status_code == 201


def test_administrateur_peut_creer_un_administrateur(create, admin):
    assert create(admin, role=RoleCode.ADMIN).status_code == 201


def test_employe_ne_peut_pas_creer_de_compte(create, employee):
    assert create(employee).status_code == 403


def test_anonyme_ne_peut_pas_creer_de_compte(api_client, db):
    assert api_client.post(LIST_URL, payload(), format="json").status_code in (401, 403)


def test_employe_ne_peut_pas_lister(client_for, employee):
    assert client_for(employee).get(LIST_URL).status_code == 403


def test_la_liste_n_expose_aucun_hash(client_for, admin, employee):
    response = client_for(admin).get(LIST_URL)
    assert response.status_code == 200
    assert "password" not in response.content.decode()
    assert employee.password not in response.content.decode()


def test_roles_attribuables_selon_le_rang(client_for, admin, super_admin):
    codes = {r["code"] for r in client_for(admin).get(reverse("roles")).data}
    assert codes == {RoleCode.ADMIN, RoleCode.EMPLOYEE}
    codes = {r["code"] for r in client_for(super_admin).get(reverse("roles")).data}
    assert codes == {RoleCode.SUPER_ADMIN, RoleCode.ADMIN, RoleCode.EMPLOYEE}


def test_administrateur_ne_peut_pas_promouvoir_en_super_admin(client_for, admin, employee):
    url = reverse("user-detail", args=[employee.pk])
    response = client_for(admin).patch(url, {"role": RoleCode.SUPER_ADMIN}, format="json")
    assert response.status_code == 403
    employee.refresh_from_db()
    assert employee.role.code == RoleCode.EMPLOYEE


def test_administrateur_ne_peut_pas_modifier_un_super_admin(client_for, admin, super_admin):
    url = reverse("user-detail", args=[super_admin.pk])
    assert client_for(admin).patch(url, {"full_name": "Pirate"}, format="json").status_code == 403


def test_on_ne_peut_pas_se_desactiver_soi_meme(client_for, admin):
    url = reverse("user-deactivate", args=[admin.pk])
    assert client_for(admin).post(url).status_code == 403


def test_desactivation_et_reactivation(client_for, admin, employee):
    client = client_for(admin)
    assert client.post(reverse("user-deactivate", args=[employee.pk])).data["status"] == "disabled"
    assert client.post(reverse("user-reactivate", args=[employee.pk])).data["status"] == "active"


def test_renvoi_d_invitation_impossible_pour_un_compte_actif(client_for, admin, employee):
    response = client_for(admin).post(reverse("user-resend-invitation", args=[employee.pk]))
    assert response.status_code == 409


def test_le_token_stocke_n_est_pas_le_token_brut(create, admin):
    create(admin)
    raw = mail.outbox[0].body.split("#token=")[1].split()[0]
    token = InvitationToken.objects.get(user__email="jean@example.com")
    assert token.token_hash != raw
    assert not InvitationToken.objects.filter(token_hash=raw).exists()


def test_filtres_de_la_liste(client_for, admin, make_user):
    make_user(email="pending@example.com", active=False)
    response = client_for(admin).get(LIST_URL, {"status": "pending"})
    assert [u["email"] for u in response.data["results"]] == ["pending@example.com"]


def test_statistiques(client_for, admin, make_user):
    make_user(active=False)
    data = client_for(admin).get(reverse("user-stats")).data
    assert data["pending"] == 1
    assert data["active"] == 1
