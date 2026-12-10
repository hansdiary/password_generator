from django.urls import path

from .views import GeneratePasswordsView

urlpatterns = [
    path("passwords/", GeneratePasswordsView.as_view(), name="generate-passwords"),
]
