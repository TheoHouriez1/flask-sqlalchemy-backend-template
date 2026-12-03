#!/bin/sh
set -e

# Migrations une seule fois, avant de lancer les workers Gunicorn
echo "-> flask db upgrade"
flask db upgrade

exec "$@"
