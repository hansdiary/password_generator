"""Erreurs métier et format d'erreur homogène pour l'API.

Toutes les erreurs renvoyées par l'API ont la forme :
    {"code": "...", "detail": "message lisible", "fields": {"champ": ["..."]} | null}
"""
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler


class DomainError(Exception):
    """Erreur métier levée par les services, indépendante de DRF."""

    status_code = status.HTTP_400_BAD_REQUEST
    code = "domain_error"
    message = "Opération impossible."
    field: str | None = None

    def __init__(self, message: str | None = None):
        super().__init__(message or self.message)
        self.message = message or self.message


def _first_message(data) -> str | None:
    if isinstance(data, list) and data:
        return _first_message(data[0])
    if isinstance(data, dict) and data:
        return _first_message(next(iter(data.values())))
    if data:
        return str(data)
    return None


def api_exception_handler(exc, context):
    if isinstance(exc, DomainError):
        fields = {exc.field: [exc.message]} if exc.field else None
        return Response(
            {"code": exc.code, "detail": exc.message, "fields": fields},
            status=exc.status_code,
        )

    response = exception_handler(exc, context)
    if response is None:
        return None  # Erreur 500 : gérée par Django, sans fuite de détails.

    if isinstance(exc, exceptions.ValidationError):
        fields = response.data if isinstance(response.data, dict) else {"non_field_errors": response.data}
        response.data = {
            "code": "invalid",
            "detail": _first_message(fields) or "Données invalides.",
            "fields": fields,
        }
        return response

    detail = response.data.get("detail") if isinstance(response.data, dict) else response.data
    code = getattr(detail, "code", None) or getattr(exc, "default_code", "error")
    response.data = {"code": code, "detail": str(detail), "fields": None}
    return response
