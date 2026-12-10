"""Création et administration des comptes utilisateurs."""
import logging

from django.db import IntegrityError, transaction

from generator.services import generate_temporary_password
from notifications.services import send_invitation_email

from ..exceptions import EmailAlreadyUsed, InvitationNotAllowed, RoleNotAssignable, UserNotManageable
from ..models import Role, User
from ..permissions import can_assign_role, can_manage_user
from . import invitation_service

logger = logging.getLogger(__name__)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def email_exists(email: str, exclude_pk=None) -> bool:
    queryset = User.objects.filter(email__iexact=normalize_email(email))
    if exclude_pk is not None:
        queryset = queryset.exclude(pk=exclude_pk)
    return queryset.exists()


def _schedule_invitation(user: User) -> None:
    raw_token = invitation_service.issue_token(user)
    # L'email ne part qu'une fois la transaction validée en base.
    transaction.on_commit(lambda: send_invitation_email(user, raw_token))


def create_user(*, actor: User, full_name: str, email: str, role: Role) -> User:
    """Crée un compte en attente d'activation et planifie l'email d'invitation.

    Le mot de passe temporaire est généré avec `secrets`, haché en Argon2, puis
    oublié : il n'est ni renvoyé, ni envoyé, ni journalisé. Le compte reste
    inactif tant que l'utilisateur n'a pas choisi son propre mot de passe.
    """
    if not can_assign_role(actor, role):
        raise RoleNotAssignable()

    email = normalize_email(email)
    if email_exists(email):
        raise EmailAlreadyUsed()

    user = User(email=email, full_name=full_name.strip(), role=role, created_by=actor, is_active=False)
    user.set_password(generate_temporary_password())

    try:
        with transaction.atomic():
            user.save()
            _schedule_invitation(user)
    except IntegrityError as exc:
        # Deux créations simultanées avec le même email : la contrainte SQL tranche.
        raise EmailAlreadyUsed() from exc

    logger.info("Compte %s créé par %s avec le rôle %s", user.pk, actor.pk, role.code)
    return user


def update_user(*, actor: User, user: User, full_name: str | None = None, role: Role | None = None) -> User:
    if not can_manage_user(actor, user):
        raise UserNotManageable()
    fields = []
    if full_name is not None:
        user.full_name = full_name.strip()
        fields.append("full_name")
    if role is not None and role.pk != user.role_id:
        if not can_assign_role(actor, role):
            raise RoleNotAssignable()
        user.role = role
        fields.append("role")
    if fields:
        user.save(update_fields=fields)
        logger.info("Compte %s modifié par %s (%s)", user.pk, actor.pk, ", ".join(fields))
    return user


def set_active(*, actor: User, user: User, active: bool) -> User:
    if not can_manage_user(actor, user):
        raise UserNotManageable()
    if user.activated_at is None:
        raise InvitationNotAllowed("Ce compte n'est pas encore activé par son titulaire.")
    user.is_active = active
    user.save(update_fields=["is_active"])
    logger.info("Compte %s %s par %s", user.pk, "réactivé" if active else "désactivé", actor.pk)
    return user


def resend_invitation(*, actor: User, user: User) -> None:
    if not can_manage_user(actor, user):
        raise UserNotManageable()
    if user.activated_at is not None:
        raise InvitationNotAllowed()
    with transaction.atomic():
        _schedule_invitation(user)
    logger.info("Invitation renvoyée pour le compte %s par %s", user.pk, actor.pk)
