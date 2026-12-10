class RoleCode:
    SUPER_ADMIN = "SUPER_ADMIN"
    ADMIN = "ADMIN"
    EMPLOYEE = "EMPLOYEE"

    ADMIN_CODES = frozenset({SUPER_ADMIN, ADMIN})


# Rang hiérarchique : un utilisateur ne peut attribuer qu'un rôle de rang
# inférieur ou égal au sien. Seul un Super Administrateur atteint le rang 100.
DEFAULT_ROLES = [
    {"code": RoleCode.SUPER_ADMIN, "label": "Super Administrateur", "rank": 100},
    {"code": RoleCode.ADMIN, "label": "Administrateur", "rank": 50},
    {"code": RoleCode.EMPLOYEE, "label": "Employé", "rank": 10},
]
