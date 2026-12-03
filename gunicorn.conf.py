"""Config Gunicorn : gunicorn -c gunicorn.conf.py wsgi:app"""
import multiprocessing
import os

bind = os.environ.get("GUNICORN_BIND", "0.0.0.0:8000")
workers = int(os.environ.get("GUNICORN_WORKERS", min(multiprocessing.cpu_count() * 2 + 1, 8)))
threads = int(os.environ.get("GUNICORN_THREADS", 2))
worker_class = "gthread"
timeout = int(os.environ.get("GUNICORN_TIMEOUT", 60))
graceful_timeout = 30
keepalive = 5

# Recycle les workers de temps en temps (évite les fuites mémoire)
max_requests = 1000
max_requests_jitter = 100

# Logs sur stdout/stderr (lisibles avec docker compose logs)
accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("GUNICORN_LOG_LEVEL", "info")

# Nginx est devant : on fait confiance à ses en-têtes X-Forwarded-*
forwarded_allow_ips = os.environ.get("FORWARDED_ALLOW_IPS", "*")
