import pytest
from django.db import IntegrityError

from accounts.constants import RoleCode
from accounts.models import Role, User


def test_les_trois_roles_existent(db):
    assert set(Role.objects.values_list("code", flat=True)) == {"SUPER_ADMIN", "ADMIN", "EMPLOYEE"}


def test_mot_de_passe_hache_en_argon2(make_user):
    user = make_user(password="Un-Secret-Tres-Long-123")
    assert user.password.startswith("argon2")
    assert "Un-Secret-Tres-Long-123" not in user.password
    assert user.check_password("Un-Secret-Tres-Long-123")


def test_unicite_email_insensible_a_la_casse_en_base(make_user, roles):
    make_user(email="jean@example.com")
    with pytest.raises(IntegrityError):
        User.objects.bulk_create([User(email="JEAN@example.com", full_name="Doublon", role=roles[RoleCode.EMPLOYEE])])


def test_statuts(make_user):
    pending = make_user(active=False)
    active = make_user()
    assert pending.status == "pending"
    assert active.status == "active"
    active.is_active = False
    assert active.status == "disabled"


def test_create_superuser(db):
    user = User.objects.create_superuser("Boss@Example.com", "Chef", "Tres-Long-Secret-987")
    assert user.role.code == RoleCode.SUPER_ADMIN
    assert user.email == "boss@example.com"
    assert user.is_active and user.is_superuser
