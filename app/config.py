"""
config.py
=========
Re-exporta constantes do módulo settings para manter compatibilidade
com imports existentes (from app.config import MONGO_URI, ...).
Novos módulos devem importar diretamente de app.settings.
"""

import os
from datetime import datetime
from app.settings import settings

# ── MongoDB ────────────────────────────────────────────────────────────────────
MONGO_URI = settings.mongo_uri
DB_NAME   = settings.db_name

# ── OPA Suite API ──────────────────────────────────────────────────────────────
OPA_TOKEN    = settings.opa_token
OPA_BASE_URL = settings.opa_base_url
OPA_LIMIT    = settings.opa_limit

# ── Business Logic ─────────────────────────────────────────────────────────────
MIGRATION_DATE = datetime(2026, 1, 7, 0, 0, 0)
BATCH_SIZE     = settings.batch_size
MAX_RESULTS    = settings.max_results

# ── Directory Paths ────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(BASE_DIR, "backend", "public")
