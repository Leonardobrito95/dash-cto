"""
AtendimentoRepository
=====================
Camada de dados única para atendimentos.

Regra de negócio de transição (transparente para o resto da aplicação):
  - Queries ANTERIORES a MIGRATION_DATE (2026-01-07): lê MongoDB (voip_ligacoes)
  - Queries POSTERIORES:                              consome OPA Suite API
  - Queries que CRUZAM a data:                       divide e combina as duas fontes

Nenhum módulo externo (routers, logic) precisa saber dessa distinção.
"""

from datetime import datetime
from typing import Optional
import logging
import pytz

from app.config import MIGRATION_DATE
from app.services import opa_client
from app.database import get_db

logger = logging.getLogger("dashboard")

# MIGRATION_DATE como timezone-aware UTC para comparações seguras
_MIGRATION_UTC = pytz.utc.localize(MIGRATION_DATE)


class AtendimentoRepository:
    """
    Interface pública:
        repo = AtendimentoRepository()
        records = repo.fetch(dt_ini, dt_fim)   # retorna lista de dicts normalizados
        dept_map = repo.get_dept_map()
        user_map = repo.get_user_map()
        motivo_map = repo.get_motivo_map()
        client_map = repo.get_client_map()
    """

    # ── Mapas de lookup ───────────────────────────────────────────────────────

    def get_dept_map(self) -> dict:
        return opa_client.build_dept_map()

    def get_user_map(self) -> dict:
        return opa_client.build_user_map()

    def get_motivo_map(self) -> dict:
        return opa_client.build_motivo_map()

    def get_client_map(self) -> dict:
        return opa_client.build_client_map()

    # ── Fetch principal ───────────────────────────────────────────────────────

    def fetch(
        self,
        dt_ini: datetime,
        dt_fim: datetime,
        status: Optional[str] = None,
        setor_id: Optional[str] = None,
        id_atendente: Optional[str] = None,
    ) -> list[dict]:
        """
        Busca registros brutos (não normalizados) para o intervalo solicitado.
        Decide automaticamente a fonte de dados com base em MIGRATION_DATE.
        """
        ini_aware = self._ensure_utc(dt_ini)
        fim_aware = self._ensure_utc(dt_fim)

        if fim_aware <= _MIGRATION_UTC:
            # 100% legado — MongoDB voip_ligacoes
            logger.info("Repository: fonte = MongoDB legado (voip_ligacoes)")
            return self._fetch_legacy(ini_aware, fim_aware)

        if ini_aware >= _MIGRATION_UTC:
            # 100% atual — OPA Suite API
            logger.info("Repository: fonte = OPA Suite API")
            return self._fetch_opa(
                ini_aware, fim_aware, status=status,
                setor_id=setor_id, id_atendente=id_atendente,
            )

        # Query cruza a data de migração — divide e combina
        logger.info("Repository: fonte = legado + OPA (query cruza MIGRATION_DATE)")
        legacy = self._fetch_legacy(ini_aware, _MIGRATION_UTC)
        opa    = self._fetch_opa(
            _MIGRATION_UTC, fim_aware, status=status,
            setor_id=setor_id, id_atendente=id_atendente,
        )
        return legacy + opa

    # ── Fontes de dados ───────────────────────────────────────────────────────

    def _fetch_opa(
        self,
        dt_ini: datetime,
        dt_fim: datetime,
        status: Optional[str] = None,
        setor_id: Optional[str] = None,
        id_atendente: Optional[str] = None,
    ) -> list[dict]:
        """Busca paginada na OPA Suite API."""
        ini_str = dt_ini.strftime("%Y-%m-%d")
        fim_str = dt_fim.strftime("%Y-%m-%d")
        return opa_client.fetch_atendimentos(
            ini_str, fim_str,
            status=status, setor_id=setor_id, id_atendente=id_atendente,
        )

    def _fetch_legacy(self, dt_ini: datetime, dt_fim: datetime) -> list[dict]:
        """
        Busca registros legado da coleção MongoDB voip_ligacoes.

        Schema esperado (voip_ligacoes):
          _id, protocolo, id_atendente, setor, status, canal,
          canal_cliente, canal_id, date (ISODate), fim (ISODate),
          origem {tipo}, motivos[], tags[], evaluations[]

        A estrutura é compatível com normalize_opa_atendimento() em logic.py,
        portanto os registros retornados aqui passam pelo mesmo pipeline de
        normalização sem tratamento especial.
        """
        try:
            db = get_db()
            cursor = db.voip_ligacoes.find(
                {
                    "date": {
                        "$gte": dt_ini,
                        "$lte": dt_fim,
                    }
                },
                # Projetar apenas campos usados pela normalização
                {
                    "_id": 1, "protocolo": 1, "id_atendente": 1, "id_user": 1,
                    "setor": 1, "status": 1, "canal": 1, "canal_cliente": 1,
                    "canal_id": 1, "origem": 1, "date": 1, "fim": 1,
                    "motivos": 1, "tags": 1, "evaluations": 1,
                },
            ).batch_size(1000)
            records = list(cursor)
            logger.info(f"Legacy MongoDB: {len(records)} registros retornados.")
            return records
        except Exception as e:
            logger.error(f"Erro ao buscar voip_ligacoes: {e}")
            return []

    # ── Utilitários ───────────────────────────────────────────────────────────

    @staticmethod
    def _ensure_utc(dt: datetime) -> datetime:
        """Garante que o datetime seja timezone-aware (UTC)."""
        if dt.tzinfo is None:
            return pytz.utc.localize(dt)
        return dt.astimezone(pytz.utc)


# Instância singleton para injeção nos routers
repo = AtendimentoRepository()
