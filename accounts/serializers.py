from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Role, User
from .permissions import can_manage_user
from .services.user_service import email_exists, normalize_email


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ["code", "label", "rank"]


class UserReadSerializer(serializers.ModelSerializer):
    """Sortie API d'un utilisateur : liste blanche stricte, jamais de mot de passe."""

    role = RoleSerializer(read_only=True)
    status = serializers.CharField(read_only=True)
    created_by = serializers.SerializerMethodField()
    can_manage = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role", "status", "created_at", "activated_at", "created_by",
                  "can_manage"]
        read_only_fields = fields

    def get_created_by(self, obj) -> str | None:
        return obj.created_by.full_name if obj.created_by else None

    def get_can_manage(self, obj) -> bool:
        request = self.context.get("request")
        return bool(request and can_manage_user(request.user, obj))


class UserCreateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150, trim_whitespace=True)
    email = serializers.EmailField(max_length=254)
    role = serializers.SlugRelatedField(slug_field="code", queryset=Role.objects.all(),
                                        error_messages={"does_not_exist": "Ce rôle n'existe pas."})

    def validate_full_name(self, value: str) -> str:
        if len(value) < 2:
            raise serializers.ValidationError("Le nom complet doit contenir au moins 2 caractères.")
        return value

    def validate_email(self, value: str) -> str:
        value = normalize_email(value)
        if email_exists(value):
            raise serializers.ValidationError("Un compte existe déjà avec cette adresse email.")
        return value


class UserUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150, min_length=2, required=False)
    role = serializers.SlugRelatedField(slug_field="code", queryset=Role.objects.all(), required=False,
                                        error_messages={"does_not_exist": "Ce rôle n'existe pas."})


class MeSerializer(serializers.ModelSerializer):
    role = RoleSerializer(read_only=True)
    is_administrator = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role", "is_administrator"]
        read_only_fields = fields


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)


class TokenSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=128, write_only=True)


class AcceptInvitationSerializer(TokenSerializer):
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)
    password_confirm = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": ["Les deux mots de passe ne correspondent pas."]})
        try:
            # Validation de base ; la similarité avec l'email est revérifiée dans le service.
            validate_password(attrs["password"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc
        return attrs


class UserStatsSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    pending = serializers.IntegerField()
    active = serializers.IntegerField()
    disabled = serializers.IntegerField()
