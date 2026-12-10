from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsAdministrator
from core.throttling import InvitationThrottle, LoginThrottle, ResendInvitationThrottle

from .models import User
from .permissions import assignable_roles
from .serializers import (
    AcceptInvitationSerializer,
    LoginSerializer,
    MeSerializer,
    RoleSerializer,
    TokenSerializer,
    UserCreateSerializer,
    UserReadSerializer,
    UserStatsSerializer,
    UserUpdateSerializer,
)
from .services import invitation_service, user_service

DetailSerializer = inline_serializer("Detail", {"detail": serializers.CharField()})


# --- Authentification -------------------------------------------------------

@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=DetailSerializer, tags=["Authentification"])
    def get(self, request):
        return Response({"detail": "Cookie CSRF défini."})


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    @extend_schema(request=LoginSerializer, responses=MeSerializer, tags=["Authentification"])
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request,
            email=serializer.validated_data["email"].strip().lower(),
            password=serializer.validated_data["password"],
        )
        if getattr(request, "axes_locked_out", False):
            return Response(
                {"code": "locked_out", "detail": "Trop de tentatives. Réessayez dans 15 minutes.", "fields": None},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        if user is None:
            # Message identique que l'email existe ou non.
            return Response(
                {"code": "invalid_credentials", "detail": "Email ou mot de passe incorrect.", "fields": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        login(request, user)  # régénère l'identifiant de session
        return Response(MeSerializer(user).data)


class LogoutView(APIView):
    @extend_schema(request=None, responses={204: None}, tags=["Authentification"])
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    @extend_schema(responses=MeSerializer, tags=["Authentification"])
    def get(self, request):
        return Response(MeSerializer(request.user).data)


# --- Rôles et utilisateurs --------------------------------------------------

class AssignableRoleListView(APIView):
    permission_classes = [IsAdministrator]

    @extend_schema(responses=RoleSerializer(many=True), tags=["Utilisateurs"])
    def get(self, request):
        return Response(RoleSerializer(assignable_roles(request.user), many=True).data)


class UserViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAdministrator]
    serializer_class = UserReadSerializer
    lookup_value_regex = "[0-9a-f-]{36}"

    def get_queryset(self):
        queryset = User.objects.select_related("role", "created_by")
        params = self.request.query_params
        if search := params.get("search", "").strip():
            queryset = queryset.filter(Q(full_name__icontains=search) | Q(email__icontains=search))
        if role := params.get("role"):
            queryset = queryset.filter(role__code=role)
        status_filter = params.get("status")
        if status_filter == User.Status.PENDING:
            queryset = queryset.filter(activated_at__isnull=True)
        elif status_filter == User.Status.ACTIVE:
            queryset = queryset.filter(activated_at__isnull=False, is_active=True)
        elif status_filter == User.Status.DISABLED:
            queryset = queryset.filter(activated_at__isnull=False, is_active=False)
        return queryset

    def get_throttles(self):
        if self.action == "resend_invitation":
            return [ResendInvitationThrottle()]
        return super().get_throttles()

    @extend_schema(
        tags=["Utilisateurs"],
        parameters=[
            OpenApiParameter("search", str, description="Nom ou email"),
            OpenApiParameter("role", str, enum=["SUPER_ADMIN", "ADMIN", "EMPLOYEE"]),
            OpenApiParameter("status", str, enum=["pending", "active", "disabled"]),
        ],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(tags=["Utilisateurs"])
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(request=UserCreateSerializer, responses={201: UserReadSerializer}, tags=["Utilisateurs"])
    def create(self, request):
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = user_service.create_user(actor=request.user, **serializer.validated_data)
        return Response(UserReadSerializer(user, context={"request": request}).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=UserUpdateSerializer, responses=UserReadSerializer, tags=["Utilisateurs"])
    def partial_update(self, request, pk=None):
        user = self.get_object()
        serializer = UserUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = user_service.update_user(actor=request.user, user=user, **serializer.validated_data)
        return Response(UserReadSerializer(user, context={"request": request}).data)

    @extend_schema(request=None, responses=UserReadSerializer, tags=["Utilisateurs"])
    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        user = user_service.set_active(actor=request.user, user=self.get_object(), active=False)
        return Response(UserReadSerializer(user, context={"request": request}).data)

    @extend_schema(request=None, responses=UserReadSerializer, tags=["Utilisateurs"])
    @action(detail=True, methods=["post"])
    def reactivate(self, request, pk=None):
        user = user_service.set_active(actor=request.user, user=self.get_object(), active=True)
        return Response(UserReadSerializer(user, context={"request": request}).data)

    @extend_schema(request=None, responses=DetailSerializer, tags=["Utilisateurs"])
    @action(detail=True, methods=["post"], url_path="resend-invitation")
    def resend_invitation(self, request, pk=None):
        user_service.resend_invitation(actor=request.user, user=self.get_object())
        return Response({"detail": "Invitation renvoyée."})

    @extend_schema(responses=UserStatsSerializer, tags=["Utilisateurs"])
    @action(detail=False, methods=["get"])
    def stats(self, request):
        users = User.objects.all()
        return Response({
            "total": users.count(),
            "pending": users.filter(activated_at__isnull=True).count(),
            "active": users.filter(activated_at__isnull=False, is_active=True).count(),
            "disabled": users.filter(activated_at__isnull=False, is_active=False).count(),
        })


# --- Invitations (publiques, limitées en débit) ------------------------------

@method_decorator(csrf_protect, name="dispatch")
class InvitationVerifyView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [InvitationThrottle]

    @extend_schema(request=TokenSerializer,
                   responses=inline_serializer("InvitationInfo", {"full_name": serializers.CharField(),
                                                                  "email": serializers.EmailField()}),
                   tags=["Invitations"])
    def post(self, request):
        serializer = TokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = invitation_service.verify_token(serializer.validated_data["token"])
        return Response({"full_name": user.full_name, "email": user.email})


@method_decorator(csrf_protect, name="dispatch")
class InvitationAcceptView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [InvitationThrottle]

    @extend_schema(request=AcceptInvitationSerializer, responses=DetailSerializer, tags=["Invitations"])
    def post(self, request):
        serializer = AcceptInvitationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            invitation_service.accept_invitation(
                serializer.validated_data["token"], serializer.validated_data["password"]
            )
        except DjangoValidationError as exc:
            raise ValidationError({"password": list(exc.messages)}) from exc
        return Response({"detail": "Mot de passe enregistré. Vous pouvez vous connecter."})
