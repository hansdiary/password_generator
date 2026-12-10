from rest_framework import status

from core.exceptions import DomainError


class EmailAlreadyUsed(DomainError):
    code = "email_taken"
    message = "Un compte existe déjà avec cette adresse email."
    field = "email"


class RoleNotAssignable(DomainError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "role_not_assignable"
    message = "Vous n'êtes pas autorisé à attribuer ce rôle."


class UserNotManageable(DomainError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "user_not_manageable"
    message = "Vous n'êtes pas autorisé à modifier ce compte."


class InvalidInvitation(DomainError):
    code = "invalid_invitation"
    message = "Ce lien n'est plus valide. Demandez une nouvelle invitation à votre administrateur."


class InvitationNotAllowed(DomainError):
    status_code = status.HTTP_409_CONFLICT
    code = "invitation_not_allowed"
    message = "Ce compte est déjà activé."
