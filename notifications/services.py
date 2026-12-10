import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


def build_invitation_url(raw_token: str) -> str:
    # Le token est placé dans le fragment (#) : le navigateur ne l'envoie jamais
    # au serveur, il n'apparaît donc ni dans les logs ni dans l'en-tête Referer.
    return f"{settings.FRONTEND_BASE_URL}/set-password/#token={raw_token}"


def send_invitation_email(user, raw_token: str) -> bool:
    """Envoie l'invitation. Ne lève pas d'exception : l'échec est journalisé
    (sans le token) et l'administrateur peut renvoyer l'invitation."""
    context = {
        "full_name": user.full_name,
        "invitation_url": build_invitation_url(raw_token),
        "ttl_hours": settings.INVITATION_TOKEN_TTL_HOURS,
    }
    message = EmailMultiAlternatives(
        subject="Activez votre compte",
        body=render_to_string("emails/invitation.txt", context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    message.attach_alternative(render_to_string("emails/invitation.html", context), "text/html")
    try:
        message.send(fail_silently=False)
    except Exception:
        logger.exception("Échec d'envoi de l'invitation pour l'utilisateur %s", user.pk)
        return False
    logger.info("Invitation envoyée à l'utilisateur %s", user.pk)
    return True
