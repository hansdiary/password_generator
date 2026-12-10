import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone

from .constants import RoleCode


class Role(models.Model):
    code = models.CharField(max_length=32, unique=True)
    label = models.CharField(max_length=64)
    rank = models.PositiveSmallIntegerField(unique=True)

    class Meta:
        ordering = ["-rank"]
        verbose_name = "rôle"

    def __str__(self) -> str:
        return self.label


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, full_name, role, password=None, **extra):
        if not email:
            raise ValueError("L'adresse email est obligatoire.")
        user = self.model(email=self.normalize_email(email).lower(), full_name=full_name, role=role, **extra)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, full_name, password=None, **extra):
        """Utilisé par `manage.py createsuperuser` pour amorcer le premier compte."""
        role = Role.objects.get(code=RoleCode.SUPER_ADMIN)
        extra.update(is_staff=True, is_superuser=True, is_active=True, activated_at=timezone.now())
        return self.create_user(email, full_name, role, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    class Status(models.TextChoices):
        PENDING = "pending", "En attente d'activation"
        ACTIVE = "active", "Actif"
        DISABLED = "disabled", "Désactivé"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # Toujours stocké en minuscules ; la contrainte Lower() couvre en plus la casse.
    email = models.EmailField(max_length=254, unique=True)
    full_name = models.CharField(max_length=150)
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="users")
    is_active = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="created_users"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    activated_at = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "utilisateur"
        constraints = [
            # Unicité insensible à la casse, garantie par la base de données.
            models.UniqueConstraint(Lower("email"), name="uniq_user_email_ci"),
        ]

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}>"

    @property
    def status(self) -> str:
        if self.activated_at is None:
            return self.Status.PENDING
        return self.Status.ACTIVE if self.is_active else self.Status.DISABLED

    @property
    def is_administrator(self) -> bool:
        return self.role.code in RoleCode.ADMIN_CODES


class InvitationToken(models.Model):
    """Token d'activation à usage unique. Seule son empreinte SHA-256 est stockée."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="invitations")
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["user", "used_at", "revoked_at"])]

    def is_usable(self, now=None) -> bool:
        now = now or timezone.now()
        return self.used_at is None and self.revoked_at is None and self.expires_at > now
