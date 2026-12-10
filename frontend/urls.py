from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", views.login_page, name="login"),
    path("set-password/", views.set_password_page, name="set-password"),
    path("generator/", views.generator_page, name="generator"),
    path("users/", views.users_page, name="users"),
    path("users/new/", views.user_create_page, name="user-create"),
]
