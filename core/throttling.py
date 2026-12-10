"""Limites de débit dédiées aux endpoints sensibles (clé : IP ou utilisateur)."""
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class LoginThrottle(AnonRateThrottle):
    scope = "login"


class InvitationThrottle(AnonRateThrottle):
    scope = "invitation"


class GeneratorThrottle(UserRateThrottle):
    scope = "generator"


class ResendInvitationThrottle(UserRateThrottle):
    scope = "resend_invitation"
