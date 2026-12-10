from rest_framework.permissions import BasePermission

from accounts.constants import RoleCode


class IsAdministrator(BasePermission):
    """Autorise les Administrateurs et Super Administrateurs actifs."""

    message = "Cette action est réservée aux administrateurs."

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        role = getattr(user, "role", None)
        return role is not None and role.code in RoleCode.ADMIN_CODES
