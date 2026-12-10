"""Règles hiérarchiques entre rôles, appliquées par les services."""
from .models import Role, User


def can_assign_role(actor: User, role: Role) -> bool:
    """Un utilisateur n'attribue qu'un rôle de rang inférieur ou égal au sien.

    Conséquence : seul un Super Administrateur peut créer un Super Administrateur.
    """
    return actor.is_active and actor.is_administrator and role.rank <= actor.role.rank


def can_manage_user(actor: User, target: User) -> bool:
    """Un administrateur gère les comptes de rang inférieur ou égal, jamais le sien."""
    if actor.pk == target.pk:
        return False
    return actor.is_active and actor.is_administrator and target.role.rank <= actor.role.rank


def assignable_roles(actor: User):
    if not actor.is_administrator:
        return Role.objects.none()
    return Role.objects.filter(rank__lte=actor.role.rank)
