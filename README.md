# Coffre : générateur de mots de passe et gestion des comptes

Application Django / Django REST Framework : génération de mots de passe avec
`secrets`, création de comptes par invitation, hachage Argon2, trois rôles
hiérarchiques, documentation OpenAPI.

## Aperçu du projet
![Capture du dashboard](public/images/dashboard.png)
![Capture du dashboard](public/images/generateur.png)
![Capture du dashboard](public/images/users.png)

## Démarrage en local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements/dev.txt

# PostgreSQL local (à adapter)
createuser -P pwgen && createdb -O pwgen pwgen
export DATABASE_URL=postgres://pwgen:motdepasse@localhost:5432/pwgen

python manage.py migrate                 # crée aussi les 3 rôles
python manage.py createsuperuser         # premier Super Administrateur
python manage.py runserver
```

Ouvrir http://localhost:8000/login/. En développement, les emails d'invitation
s'affichent dans la console, lien d'activation compris.

## Tests

```bash
pytest                                                     # SQLite en mémoire
TEST_DATABASE_URL=postgres://pwgen:...@localhost/pwgen pytest   # PostgreSQL (recommandé en CI)
```

## Production (Docker)

```bash
cp .env.example .env        # renseigner toutes les valeurs
# placer fullchain.pem et privkey.pem dans deploy/certs/, adapter deploy/nginx.conf
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

Avant la mise en ligne : `python manage.py check --deploy` doit être sans
avertissement, `DJANGO_ADMIN_URL` doit être un chemin non devinable, et la
sauvegarde de la base PostgreSQL doit être planifiée.

## Architecture

| Application | Rôle |
|---|---|
| `core/` | Permissions communes, throttling, format d'erreur, filtre de logs, en-têtes de sécurité |
| `accounts/` | Modèles `Role`, `User`, `InvitationToken` ; services de création et d'invitation ; API |
| `generator/` | Service de génération (Python pur) et estimation d'entropie |
| `notifications/` | Envoi des emails d'invitation |
| `frontend/` | Pages HTML et modules JavaScript qui consomment l'API |

## API (`/api/v1/`)

Documentation interactive : `/api/v1/docs/` (réservée aux administrateurs).

| Méthode | Endpoint | Accès |
|---|---|---|
| GET | `auth/csrf/` | Public |
| POST | `auth/login/` | Public, limité et verrouillé après 5 échecs |
| POST | `auth/logout/` | Authentifié |
| GET | `auth/me/` | Authentifié |
| POST | `generator/passwords/` | Authentifié |
| GET | `roles/` | Admin+ (rôles attribuables par l'appelant) |
| GET, POST | `users/` | Admin+ |
| GET, PATCH | `users/{id}/` | Admin+ |
| POST | `users/{id}/deactivate/`, `users/{id}/reactivate/` | Admin+ |
| POST | `users/{id}/resend-invitation/` | Admin+, limité |
| GET | `users/stats/` | Admin+ |
| POST | `invitations/verify/`, `invitations/accept/` | Public, limité |

## Règles de sécurité appliquées

- **Rôles** : un utilisateur n'attribue qu'un rôle de rang inférieur ou égal
  au sien. Seul un Super Administrateur crée un Super Administrateur. Personne
  ne modifie son propre compte ni un compte de rang supérieur.
- **Mot de passe temporaire** : généré avec `secrets`, haché en Argon2, jamais
  renvoyé, envoyé ni journalisé. Le compte reste inactif jusqu'à l'activation.
- **Tokens d'invitation** : 256 bits, seule l'empreinte SHA-256 est stockée,
  usage unique garanti par verrou de ligne, expiration configurable (48 h par
  défaut), révocation des anciens tokens à chaque renvoi. Le token est placé
  dans le fragment de l'URL (`#token=`), jamais transmis au serveur dans l'URL.
- **Emails uniques** : normalisés en minuscules et protégés par une contrainte
  `UNIQUE (LOWER(email))` dans PostgreSQL.
- **Sessions** : cookies `HttpOnly`, `Secure`, `SameSite=Lax`, préfixe `__Host-`
  en production, CSRF vérifié sur chaque écriture, y compris la connexion.
- **Réponses** : aucun hash ni mot de passe dans l'API, `Cache-Control: no-store`,
  CSP stricte sans script en ligne, message d'échec de connexion identique que
  l'email existe ou non.
- **Logs** : filtre qui masque mots de passe, tokens et cookies en dernier
  recours ; Nginx journalise les URL sans chaîne de requête.
