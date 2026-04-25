"""
Schemas / Query Models
======================
Modelos Pydantic usados como Depends() nos endpoints.
Centraliza validação de input — os routers não precisam repetir lógica de parse.
"""

from pydantic import BaseModel, field_validator, model_validator
from fastapi import Query, HTTPException
from typing import Optional, List
from datetime import datetime


class DateRangeQuery:
    """
    Dependency class para validação de intervalo de datas nos endpoints.

    Uso nos routers:
        @router.get("/meu-endpoint")
        async def handler(q: DateRangeQuery = Depends()):
            ini, fim = q.dt_ini, q.dt_fim
            ini_str, fim_str = q.ini_str, q.fim_str

    Valida:
      - Formato ISO 8601
      - Data inicial <= data final
      - Intervalo máximo de 120 dias
    """

    MAX_DAYS = 120

    def __init__(
        self,
        start: str = Query(..., description="Data inicial ISO 8601 (ex: 2026-01-01)"),
        end:   str = Query(..., description="Data final ISO 8601 (ex: 2026-03-31)"),
        setor: Optional[str] = Query(
            None,
            description="Filtro de setor: 'centro_solucao', 'comercial' ou 'todos'",
            pattern=r"^(centro_solucao|comercial|todos)$",
        ),
    ):
        self.dt_ini, self.dt_fim = self._parse_and_validate(start, end)
        self.ini_str = self.dt_ini.strftime("%Y-%m-%d")
        self.fim_str = self.dt_fim.strftime("%Y-%m-%d")
        self.setor   = setor if setor != "todos" else None

    @classmethod
    def _parse_and_validate(cls, start: str, end: str):
        import pytz
        try:
            dt_ini = datetime.fromisoformat(start.replace("Z", "+00:00"))
            dt_fim = datetime.fromisoformat(end.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            raise HTTPException(
                status_code=422,
                detail="Formato de data inválido. Use ISO 8601 (ex: 2026-01-15 ou 2026-01-15T00:00:00).",
            )

        if dt_ini > dt_fim:
            raise HTTPException(
                status_code=422,
                detail="A data inicial não pode ser posterior à data final.",
            )

        # Ajusta fim para fim-do-dia se veio só a data (sem horário)
        if dt_fim.hour == 0 and dt_fim.minute == 0 and dt_fim.second == 0:
            dt_fim = dt_fim.replace(hour=23, minute=59, second=59, microsecond=999999)

        if (dt_fim - dt_ini).days > cls.MAX_DAYS:
            raise HTTPException(
                status_code=400,
                detail=f"Intervalo máximo: {cls.MAX_DAYS} dias (4 meses).",
            )

        return dt_ini, dt_fim


class AgentFilterQuery(DateRangeQuery):
    """
    Extensão de DateRangeQuery com suporte a exclusão de agentes.
    Uso: endpoints de equipe e TMA que aceitam excluded_agents.
    """

    def __init__(
        self,
        start: str = Query(...),
        end:   str = Query(...),
        setor: Optional[str] = Query(None, pattern=r"^(centro_solucao|comercial|todos)$"),
        excluded_agents: Optional[List[str]] = Query(None),
    ):
        super().__init__(start=start, end=end, setor=setor)
        self.excluded_agents = excluded_agents or []
