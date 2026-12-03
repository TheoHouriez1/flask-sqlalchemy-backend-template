# Flask SQLAlchemy Backend Template

<p align="center">
   <strong>Une base propre et pragmatique pour lancer rapidement une API Flask.</strong>
</p>

<p align="center">
   <a href="https://github.com/TheoHouriez1/flask-sqlalchemy-backend-template"><img src="https://img.shields.io/github/last-commit/TheoHouriez1/flask-sqlalchemy-backend-template?style=flat-square&label=derni%C3%A8re%20mise%20%C3%A0%20jour" alt="Dernière mise à jour"></a>
   <a href="https://flask.palletsprojects.com/"><img src="https://img.shields.io/badge/Flask-3.1-000000?style=flat-square&logo=flask&logoColor=white" alt="Flask 3.1"></a>
   <a href="https://www.postgresql.org/"><img src="https://img.shields.io/badge/PostgreSQL%20%7C%20SQL%20Server-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL | SQL Server"></a>
   <a href="https://github.com/TheoHouriez1/flask-sqlalchemy-backend-template"><img src="https://img.shields.io/github/repo-size/TheoHouriez1/flask-sqlalchemy-backend-template?style=flat-square&label=taille%20du%20d%C3%A9p%C3%B4t" alt="Taille du dépôt"></a>
</p>

Template perso pour démarrer un backend Flask + SQLAlchemy sans reconstruire
la même architecture à chaque projet. Il arrive **vide** (aucun modèle, seule
la route `/health`) et fonctionne avec **PostgreSQL** ou **SQL Server**.

## Démarrage rapide

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt

docker compose up -d postgres    # ou : docker compose up -d sqlserver
flask run
```

Au premier `flask run` :

- le `.env` est créé automatiquement à partir de `.env.example` ;
- les migrations sont appliquées automatiquement (`flask db upgrade`).

L'API tourne sur http://127.0.0.1:5001 → `GET /health` doit renvoyer
`"database": "ok"`.

> Port 5001 et pas 5000 : sur macOS le port 5000 est occupé par AirPlay.
> Modifiable dans `.flaskenv` (`FLASK_RUN_PORT`).

## Choisir la base

Une seule ligne `DATABASE_URL` active dans `.env` :

| Base | `DATABASE_URL` |
| --- | --- |
| PostgreSQL (Docker) | `postgresql://postgres:postgres@localhost:5432/app_db` |
| SQL Server (Docker) | `mssql+pymssql://sa:Str0ng_Passw0rd@localhost:1433/app_db` |
| SQL Server existant | `mssql+pymssql://user:password@serveur:1433/ma_base` |

- Les deux drivers (`psycopg2-binary`, `pymssql`) sont dans `requirements.txt`,
  aucun driver ODBC à installer.
- `DATABASE_URL` est **obligatoire** : l'app refuse de démarrer sans (fail fast).
- Si la base est injoignable, le serveur démarre quand même, l'erreur est
  loggée et `/health` renvoie `503`.
- Le conteneur SQL Server crée la base `app_db` tout seul (via son
  healthcheck). Sur Mac Apple Silicon il tourne via Rosetta (pas d'image ARM).

> Besoin de `pyodbc` (auth Windows, Azure AD…) ? `pip install pyodbc`, installer
> le *ODBC Driver 18 for SQL Server*, puis :
> `mssql+pyodbc://user:pwd@serveur/base?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes`

## Stack

| Technologie | Rôle |
| --- | --- |
| Flask 3.1 | API, application factory et Blueprints |
| Flask-SQLAlchemy 3.1 / SQLAlchemy 2.0 | ORM |
| Flask-Migrate 4.1 | Migrations Alembic (auto au démarrage en dev) |
| Marshmallow 4 | Validation / sérialisation |
| Flask-Cors 6 | CORS |
| Gunicorn | Serveur WSGI de production |
| Nginx | Reverse proxy devant Gunicorn |
| PostgreSQL 17 / SQL Server 2022 | Bases supportées |

## Structure du projet

```
app/
├── __init__.py       # create_app() : factory principale
├── bootstrap.py      # migrations auto au démarrage
├── errors.py         # erreurs renvoyées en JSON
├── extensions.py     # instances partagées (db, migrate, cors)
├── models/           # tables SQLAlchemy          (vide)
├── routes/           # Blueprints (/health)
├── schemas/          # validation Marshmallow      (vide)
└── services/         # logique métier              (vide)
migrations/           # Alembic (versions/ vide au départ)
nginx/nginx.conf      # reverse proxy -> Gunicorn
config.py             # config Dev / Testing / Production
wsgi.py               # point d'entrée (flask run + gunicorn)
gunicorn.conf.py      # config Gunicorn
Dockerfile
docker-compose.yml    # Postgres | SQL Server + API (Gunicorn) + Nginx
docker-entrypoint.sh  # flask db upgrade puis gunicorn
.flaskenv             # config de la commande flask (sans secrets)
.env.example          # modèle du .env (copié automatiquement)
```

## Ajouter un domaine

Exemple avec `products` :

**1. Modèle** — `app/models/product.py`

```python
from app.extensions import db


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
```

Puis dans `app/models/__init__.py` :

```python
from app.models.product import Product
```

**2. Schema** — `app/schemas/product_schema.py`

```python
from marshmallow import Schema, fields


class ProductSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(required=True)


product_schema = ProductSchema()
products_schema = ProductSchema(many=True)
```

**3. Blueprint** — `app/routes/products.py`

```python
from flask import Blueprint, request

from app.extensions import db
from app.models import Product
from app.schemas.product_schema import product_schema, products_schema

bp = Blueprint("products", __name__, url_prefix="/products")


@bp.get("/")
def list_products():
    products = db.session.execute(db.select(Product)).scalars().all()
    return products_schema.dump(products)


@bp.post("/")
def create_product():
    product = Product(**product_schema.load(request.get_json() or {}))
    db.session.add(product)
    db.session.commit()
    return product_schema.dump(product), 201
```

Puis l'ajouter à `BLUEPRINTS` dans `app/routes/__init__.py`.
Une erreur de validation Marshmallow renvoie automatiquement un `422` JSON.

**4. Migration**

```bash
flask db migrate -m "add products"
```

Elle est appliquée automatiquement au prochain `flask run`
(ou `flask db upgrade` à la main).

## Production : Gunicorn + Nginx

### Avec Docker

Dans `.env` :

```bash
SECRET_KEY=...                 # python -c "import secrets; print(secrets.token_hex(32))"
COMPOSE_PROFILES=postgres      # ou sqlserver
DOCKER_DATABASE_URL=postgresql://postgres:postgres@postgres:5432/app_db
# DOCKER_DATABASE_URL=mssql+pymssql://sa:Str0ng_Passw0rd@sqlserver:1433/app_db
```

```bash
docker compose up -d --build
curl http://localhost:8080/health
```

Chaîne : `Nginx :8080` → `Gunicorn :8000` → `Postgres :5432` / `SQL Server :1433`.
Les migrations tournent une seule fois au démarrage du conteneur
(`docker-entrypoint.sh`), avant de lancer les workers.

> `DOCKER_DATABASE_URL` est séparée de `DATABASE_URL` car dans Docker l'hôte
> est le nom du service (`postgres`, `sqlserver`) et pas `localhost`.

### Sans Docker (serveur Linux)

```bash
export APP_ENV=production SECRET_KEY=... DATABASE_URL=... BEHIND_PROXY=true
flask db upgrade
gunicorn -c gunicorn.conf.py wsgi:app
```

Puis copier `nginx/nginx.conf` dans `/etc/nginx/conf.d/`, remplacer
`server api:8000;` par `server 127.0.0.1:8000;` et `sudo nginx -s reload`.

> Gunicorn ne tourne pas sous Windows (il n'y est pas installé) :
> en local, utiliser `flask run`.

## Variables d'environnement

| Variable | Défaut | Rôle |
| --- | --- | --- |
| `APP_ENV` | `development` | `development`, `testing` ou `production` |
| `DATABASE_URL` | — | **Obligatoire** (Postgres ou SQL Server) |
| `SECRET_KEY` | `dev-secret-change-me` | **Obligatoire et unique en prod** |
| `CORS_ORIGINS` | `*` | Origines autorisées, séparées par des virgules |
| `AUTO_MIGRATE` | `true` (dev) / `false` (prod) | Migrations auto au démarrage |
| `BEHIND_PROXY` | `false` | Lit les en-têtes `X-Forwarded-*` (Nginx) |
| `TEST_DATABASE_URL` | `DATABASE_URL` | Base utilisée en `testing` |
| `COMPOSE_PROFILES` | — | Base lancée par Docker : `postgres` ou `sqlserver` |
| `DOCKER_DATABASE_URL` | URL Postgres du service | `DATABASE_URL` du conteneur api |
| `GUNICORN_WORKERS` | `2 × CPU + 1` (max 8) | Nombre de workers |
| `NGINX_PORT` | `8080` | Port exposé par Nginx |

## Routes disponibles

| Méthode | Route | Description |
| --- | --- | --- |
| `GET` | `/health` | État de l'API et de la base (`503` si base KO) |

## CI

`.github/workflows/verify.yml` vérifie à chaque PR :

- `flask run` sur un clone propre avec PostgreSQL ;
- la stack Docker complète Nginx → Gunicorn → base, pour **PostgreSQL et SQL Server**.
