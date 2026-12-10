import logging

from django.core import mail

from notifications.services import build_invitation_url, send_invitation_email


def test_lien_avec_token_dans_le_fragment(settings):
    settings.FRONTEND_BASE_URL = "https://app.test"
    assert build_invitation_url("abc") == "https://app.test/set-password/#token=abc"


def test_envoi_texte_et_html(make_user):
    user = make_user(active=False)
    assert send_invitation_email(user, "tok123") is True
    message = mail.outbox[0]
    assert "tok123" in message.body
    assert "tok123" in message.alternatives[0][0]


def test_echec_d_envoi_journalise_sans_le_token(make_user, monkeypatch, caplog):
    user = make_user(active=False)

    def boom(*args, **kwargs):
        raise ConnectionError("SMTP indisponible")

    monkeypatch.setattr("django.core.mail.EmailMultiAlternatives.send", boom)
    with caplog.at_level(logging.ERROR):
        assert send_invitation_email(user, "secret-token-xyz") is False
    assert "secret-token-xyz" not in caplog.text
