from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.throttling import GeneratorThrottle

from .serializers import GenerateRequestSerializer, GenerateResponseSerializer
from .services import generate_passwords
from .strength import estimate_strength


class GeneratePasswordsView(APIView):
    """Génère un ou plusieurs mots de passe. Rien n'est stocké ni journalisé."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [GeneratorThrottle]

    @extend_schema(request=GenerateRequestSerializer, responses=GenerateResponseSerializer,
                   tags=["Générateur"])
    def post(self, request):
        serializer = GenerateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        policy = serializer.validated_data["policy"]
        pool_size = len(policy.alphabet)

        response = Response({
            "passwords": generate_passwords(policy, serializer.validated_data["count"]),
            "pool_size": pool_size,
            "strength": estimate_strength(policy.length, pool_size).as_dict(),
        })
        response["Cache-Control"] = "no-store"
        return response
