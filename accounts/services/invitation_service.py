"""Émission et consommation des tokens d'invitation (usage unique, expirables)."""
import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone

from ..exceptions import InvalidInvitation
from ..models import InvitationToken, User


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def revoke_pending_tokens(user: User) -> None:
    InvitationToken.objects.filter(user=user, used_at__isnull=True, revoked_at__isnull=True).update(
        revoked_at=timezone.now()
    )


def issue_token(user: User) -> str:
    """Crée un nouveau token et révoque les précédents. Renvoie le token brut,
    qui n'est jamais stocké : il ne doit servir qu'à construire l'email."""
    revoke_pending_tokens(user)
    raw_token = secrets.token_urlsafe(32)  # 256 bits d'entropie
    InvitationToken.objects.create(
        user=user,
        token_hash=hash_token(raw_token),
        expires_at=timezone.now() + timedelta(hours=settings.INVITATION_TOKEN_TTL_HOURS),
    )
    return raw_token


def _get_usable_token(raw_token: str, *, for_update: bool = False) -> InvitationToken:
    if not raw_token or len(raw_token) > 128:
        raise InvalidInvitation()
    queryset = InvitationToken.objects.select_related("user", "user__role")
    if for_update:
        queryset = queryset.select_for_update()
    token = queryset.filter(token_hash=hash_token(raw_token)).first()
    # Même erreur quel que soit le motif (inconnu, expiré, utilisé, révoqué).
    if token is None or not token.is_usable() or token.user.activated_at is not None:
        raise InvalidInvitation()
    return token


def verify_token(raw_token: str) -> User:
    return _get_usable_token(raw_token).user


def accept_invitation(raw_token: str, new_password: str) -> User:
    """Définit le mot de passe choisi, active le compte et consomme le token."""
    with transaction.atomic():
        token = _get_usable_token(raw_token, for_update=True)
        user = token.user
        validate_password(new_password, user=user)  # lève django ValidationError

        now = timezone.now()
        user.set_password(new_password)
        user.is_active = True
        user.activated_at = now
        user.save(update_fields=["password", "is_active", "activated_at"])

        token.used_at = now
        token.save(update_fields=["used_at"])
        revoke_pending_tokens(user)
    return user
