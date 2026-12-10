from .base import *  # noqa: F401,F403
from .base import env

DEBUG = True
SECRET_KEY = env("DJANGO_SECRET_KEY", default="dev-insecure-key-ne-pas-utiliser-en-production")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

# En développement, les emails s'affichent dans la console (lien d'invitation inclus).
# Ce comportement est réservé au poste du développeur.
