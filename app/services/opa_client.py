"""
OPA Suite API Client
====================
Centraliza todas as chamadas à API REST do OPA Suite.
- Paginação automática
- Cache plugável via CacheBackend (InMemory por padrão, Redis no futuro)
- Tratamento padronizado de erros
"""

import logging
import requests
from typing import Optional

from app.config import OPA_TOKEN, OPA_BASE_URL
from app.database import get_db
from app.cache import cache
from app.settings import settings

logger = logging.getLogger("dashboard")

# ── Headers compartilhados ────────────────────────────────────────────────────
_HEADERS = {
    "Authorization": f"Bearer {OPA_TOKEN}",
    "Content-Type": "application/json",
    "Accept": "application/json",
}

_CACHE_TTL = settings.cache_ttl   # segundos — configurável via .env


# ── HTTP helper ───────────────────────────────────────────────────────────────

def _get(path: str, payload: dict, timeout: int = 30) -> dict:
    """Executa GET com JSON body e retorna o JSON parseado."""
    resp = requests.get(
        f"{OPA_BASE_URL}{path}",
        headers=_HEADERS,
        json=payload,
        timeout=timeout,
    )
    resp.raise_for_status()
    if not resp.text.strip():
        logger.warning(f"Resposta vazia da API em {path}")
        return {}
    return resp.json()


def _fetch_all(path: str, payload_filter: Optional[dict] = None) -> list:
    """
    Busca todas as páginas de um endpoint paginado de forma sequencial.
    Usa paginação baseada em 'skip' e 'limit'.
    """
    page_size     = 1000
    payload_filter = payload_filter or {}
    all_records   = []
    skip_count    = 0

    while True:
        try:
            data = _get(
                path,
                {"filter": payload_filter, "options": {"limit": page_size, "skip": skip_count}},
            )
        except Exception as e:
            logger.error(f"OPA API error {path} skip {skip_count}: {e}")
            break

        recs = data.get("data", [])
        if not isinstance(recs, list):
            recs = []

        if not recs:
            break

        all_records.extend(recs)

        if len(recs) < page_size:
            break

        skip_count += page_size

    logger.info(f"OPA {path}: {len(all_records)} registros retornados.")
    return all_records


# ── Funções públicas ──────────────────────────────────────────────────────────

def fetch_atendimentos(
    data_inicial: str,
    data_final: str,
    status: Optional[str] = None,
    setor_id: Optional[str] = None,
    id_atendente: Optional[str] = None,
) -> list[dict]:
    """
    Busca atendimentos por data de abertura com paginação automática.
    Não usa cache — dados transacionais mudam a cada request.
    """
    fil: dict = {
        "dataInicialAbertura": data_inicial,
        "dataFinalAbertura": data_final,
    }
    if status:
        fil["status"] = status
    if setor_id:
        fil["setor"] = setor_id
    if id_atendente:
        fil["id_atendente"] = id_atendente

    return _fetch_all("/atendimento", fil)


def build_dept_map() -> dict:
    """Retorna dict {dept_id -> nome_dept} do MongoDB. Cache TTL configurável."""
    cached = cache.get("dept_map")
    if cached is not None:
        return cached

    db = get_db()
    depts = list(db.departamentos.find({}, {"_id": 1, "nome": 1}))
    result = {str(d["_id"]): d.get("nome", "Sem Setor") for d in depts}
    cache.set("dept_map", result, ttl=_CACHE_TTL)
    return result


def build_user_map() -> dict:
    """Retorna dict {user_id -> nome_user} do MongoDB. Cache TTL configurável."""
    cached = cache.get("user_map")
    if cached is not None:
        return cached

    db = get_db()
    users = list(db.usuarios.find({}, {"_id": 1, "nome": 1}))
    result = {str(u["_id"]): u.get("nome", "Desconhecido") for u in users}
    cache.set("user_map", result, ttl=_CACHE_TTL)
    return result


def build_motivo_map() -> dict:
    """Retorna dict {motivo_id -> nome_motivo} do MongoDB. Cache TTL configurável."""
    cached = cache.get("motivo_map")
    if cached is not None:
        return cached

    db = get_db()
    motivos = list(db.motivo_atendimentos.find({}, {"_id": 1, "nome": 1, "motivo": 1}))
    result = {str(m["_id"]): m.get("motivo", m.get("nome", "Sem Motivo")) for m in motivos}
    cache.set("motivo_map", result, ttl=_CACHE_TTL)
    return result


def build_client_map() -> dict:
    """
    Retorna dict {id_user -> numero_pabx} da coleção clientes_users.
    Cache TTL configurável.
    """
    cached = cache.get("client_map")
    if cached is not None:
        return cached

    db = get_db()
    clientes = list(db.clientes_users.find({}, {"_id": 1, "pabx": 1, "nome": 1}))
    result = {}
    for c in clientes:
        cid  = str(c["_id"])
        pabx = c.get("pabx", "") or ""
        nome = c.get("nome", "") or ""
        result[cid] = pabx.strip() or nome.strip()
    cache.set("client_map", result, ttl=_CACHE_TTL)
    return result
