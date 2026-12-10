"""Pages HTML. Elles ne contiennent aucune logique métier : le JavaScript
consomme l'API. Les contrôles d'accès ici évitent seulement d'afficher une page
inutile ; l'API reste la seule autorité."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET


def administrator_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_administrator:
            return redirect("dashboard")
        return view(request, *args, **kwargs)

    return wrapper


@require_GET
@ensure_csrf_cookie
def login_page(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "frontend/login.html")


@require_GET
@ensure_csrf_cookie
def set_password_page(request):
    response = render(request, "frontend/set_password.html")
    response["Referrer-Policy"] = "no-referrer"
    return response


@require_GET
@ensure_csrf_cookie
@login_required
def dashboard(request):
    return render(request, "frontend/dashboard.html", {"active": "dashboard"})


@require_GET
@ensure_csrf_cookie
@login_required
def generator_page(request):
    return render(request, "frontend/generator.html", {"active": "generator"})


@require_GET
@ensure_csrf_cookie
@administrator_required
def users_page(request):
    return render(request, "frontend/users.html", {"active": "users"})


@require_GET
@ensure_csrf_cookie
@administrator_required
def user_create_page(request):
    return render(request, "frontend/user_form.html", {"active": "users"})
