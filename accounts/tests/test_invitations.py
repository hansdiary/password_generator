from datetime import timedelta

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from accounts.models import InvitationToken
from accounts.services import invitation_service

VERIFY = reverse("invitation-verify")
ACCEPT = reverse("invitation-accept")
NEW_PASSWORD = "Mon-Nouveau-Secret-2026!"


@pytest.fixture
def pending(make_user):
    return make_user(email="jean@example.com", active=False)


@pytest.fixture
def raw_token(pending):
    return invitation_service.issue_token(pending)


def accept(client, token, password=NEW_PASSWORD, confirm=None):
    return client.post(ACCEPT, {"token": token, "password": password,
                                "password_confirm": confirm if confirm is not None else password}, format="json")


def test_verification_d_un_token_valide(api_client, raw_token):
    response = api_client.post(VERIFY, {"token": raw_token}, format="json")
    assert response.status_code == 200
    assert response.data["email"] == "jean@example.com"


def test_activation_definit_le_mot_de_passe(api_client, pending, raw_token):
    assert accept(api_client, raw_token).status_code == 200
    pending.refresh_from_db()
    assert pending.is_active and pending.activated_at is not None
    assert pending.check_password(NEW_PASSWORD)
    assert pending.password.startswith("argon2")


def test_token_a_usage_unique(api_client, raw_token):
    assert accept(api_client, raw_token).status_code == 200
    second = accept(api_client, raw_token, password="Un-Autre-Secret-2026!")
    assert second.status_code == 400
    assert second.data["code"] == "invalid_invitation"


def test_token_expire_refuse(api_client, raw_token):
    InvitationToken.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    assert api_client.post(VERIFY, {"token": raw_token}, format="json").status_code == 400
    assert accept(api_client, raw_token).status_code == 400


def test_token_inconnu_refuse_avec_le_meme_message(api_client, raw_token):
    InvitationToken.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    expired = api_client.post(VERIFY, {"token": raw_token}, format="json").data
    unknown = api_client.post(VERIFY, {"token": "inexistant"}, format="json").data
    assert expired == unknown


def test_un_nouveau_token_revoque_l_ancien(api_client, pending, raw_token):
    new_token = invitation_service.issue_token(pending)
    assert accept(api_client, raw_token).status_code == 400
    assert accept(api_client, new_token).status_code == 200


def test_renvoi_par_l_administrateur(client_for, admin, pending, raw_token, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        response = client_for(admin).post(reverse("user-resend-invitation", args=[pending.pk]))
    assert response.status_code == 200
    assert len(mail.outbox) == 1
    assert InvitationToken.objects.filter(user=pending, revoked_at__isnull=False).count() == 1


def test_mot_de_passe_faible_refuse(api_client, pending, raw_token):
    response = accept(api_client, raw_token, password="12345678")
    assert response.status_code == 400
    assert "password" in response.data["fields"]
    pending.refresh_from_db()
    assert not pending.is_active


def test_mot_de_passe_proche_de_l_email_refuse(api_client, pending, raw_token):
    assert accept(api_client, raw_token, password="jean@example.com").status_code == 400


def test_confirmation_differente_refusee(api_client, raw_token):
    assert accept(api_client, raw_token, confirm="Autre-Chose-2026!!").status_code == 400


def test_expiration_par_defaut(pending, settings):
    settings.INVITATION_TOKEN_TTL_HOURS = 48
    invitation_service.issue_token(pending)
    token = InvitationToken.objects.filter(user=pending).latest("created_at")
    delta = token.expires_at - timezone.now()
    assert timedelta(hours=47, minutes=59) < delta <= timedelta(hours=48)


def test_connexion_possible_apres_activation(api_client, raw_token):
    accept(api_client, raw_token)
    response = api_client.post(reverse("auth-login"), {"email": "jean@example.com", "password": NEW_PASSWORD},
                               format="json")
    assert response.status_code == 200
