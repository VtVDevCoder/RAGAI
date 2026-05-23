"""
config/settings/test.py

O base.py chama env('POSTGRES_DB'), env('CELERY_BROKER_URL') etc. de forma
obrigatória no momento do import — antes que qualquer override nosso seja
aplicado. A solução é injetar valores dummy no os.environ ANTES do
from .base import *, impedindo que o environ.Env exploda por variáveis ausentes.
"""
import os
import tempfile

# ── injeta variáveis obrigatórias antes que base.py as leia ──────────────────
# Só define se ainda não estiver no ambiente (não sobrescreve .env real).
_test_env_defaults = {
    # banco — valor irrelevante, será sobrescrito abaixo
    "POSTGRES_DB":       "test_db",
    "POSTGRES_USER":     "test_user",
    "POSTGRES_PASSWORD": "test_pass",
    "POSTGRES_HOST":     "localhost",
    "POSTGRES_PORT":     "5432",
    # celery — idem
    "CELERY_BROKER_URL":    "memory://",
    "CELERY_RESULT_BACKEND": "cache+memory://",
    # django
    "SECRET_KEY": "test-secret-key-not-used-in-production",
    "DEBUG":      "True",
}
for key, value in _test_env_defaults.items():
    os.environ.setdefault(key, value)

# Agora base.py pode ser importado sem explodir
from .base import *  # noqa: F401, F403

# ── banco: SQLite em memória (sem Docker, sem Postgres) ──────────────────────
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME":   ":memory:",
    }
}

# ── celery: síncrono, sem worker nem Redis ───────────────────────────────────
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_URL = "memory://"
CELERY_RESULT_BACKEND = "cache+memory://"

# ── media em diretório temporário isolado ────────────────────────────────────
MEDIA_ROOT = tempfile.mkdtemp()

# ── hasher rápido ────────────────────────────────────────────────────────────
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# ── e-mail descartado ────────────────────────────────────────────────────────
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# ── sem logs poluindo a saída do pytest ──────────────────────────────────────
LOGGING = {}
