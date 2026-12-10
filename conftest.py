import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from accounts.constants import RoleCode
from accounts.models import Role, User

STRONG_PASSWORD = "Correct-Horse-Battery-42!"


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def roles(db):
    return {role.code: role for role in Role.objects.all()}


@pytest.fixture
def make_user(db, roles):
    counter = {"n": 0}

    def _make(role_code=RoleCode.EMPLOYEE, *, email=None, active=True, password=STRONG_PASSWORD):
        counter["n"] += 1
        email = email or f"user{counter['n']}@example.com"
        extra = {"is_active": active}
        if active:
            from django.utils import timezone
            extra["activated_at"] = timezone.now()
        return User.objects.create_user(email, f"Utilisateur {counter['n']}", roles[role_code], password, **extra)

    return _make


@pytest.fixture
def super_admin(make_user):
    return make_user(RoleCode.SUPER_ADMIN, email="root@example.com")


@pytest.fixture
def admin(make_user):
    return make_user(RoleCode.ADMIN, email="admin@example.com")


@pytest.fixture
def employee(make_user):
    return make_user(RoleCode.EMPLOYEE, email="employe@example.com")


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def client_for(api_client):
    def _client(user):
        api_client.force_authenticate(user=user)
        return api_client

    return _client
