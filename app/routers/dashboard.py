"""
Dashboard Router — OPA Suite API
=================================
Todos os endpoints usam Depends(DateRangeQuery) para validação centralizada.
A fonte de dados é abstraída pelo AtendimentoRepository.
Chamadas síncronas à API rodadas em threads (asyncio.to_thread)
para não bloquear o event loop do FastAPI.
"""

import asyncio
from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import StreamingResponse
from typing import Optional, List
from datetime import datetime, timedelta
from collections import Counter, defaultdict
import logging
import pytz

from app.models.schemas import DateRangeQuery, AgentFilterQuery
from app.repositories.atendimento_repo import repo
from app.services.opa_client import build_motivo_map, build_client_map
from app.core.logic import (
    normalize_many, filter_by_setor,
    calculate_fcr_from_records, formatar_tempo_inteligente,
    generate_excel_report_from_records, to_sp, get_setor_list,
)

router = APIRouter()
logger = logging.getLogger("dashboard")
SP_TZ  = pytz.timezone("America/Sao_Paulo")


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _load(ini_str: str, fim_str: str, dt_ini: datetime, dt_fim: datetime,
                setor: Optional[str] = None) -> list:
    """Busca + normaliza + filtra atendimentos em paralelo (threads)."""
    dept_map, user_map, raw = await asyncio.gather(
        asyncio.to_thread(repo.get_dept_map),
        asyncio.to_thread(repo.get_user_map),
        asyncio.to_thread(repo.fetch, dt_ini, dt_fim),
    )
    records = normalize_many(raw, dept_map, user_map)
    return filter_by_setor(records, setor)


def _ser(dt) -> Optional[str]:
    s = to_sp(dt)
    return s.isoformat() if s else None


# ── KPIs ──────────────────────────────────────────────────────────────────────

@router.get("/ligacoes/kpis")
async def get_ligacoes_kpis(q: DateRangeQuery = Depends()):
    try:
        records = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor)

        finalizados  = [r for r in records if r["status_raw"] == "F"]
        em_andamento = [r for r in records if r["status_raw"] == "EA"]
        total        = len(records)

        atendidas = sum(1 for r in finalizados if r.get("id_atendente"))

        na_list = [
            r for r in records
            if r.get("canal") == "pabx" and not r.get("id_atendente")
        ]
        na_nums = {r["numero_origem"] for r in na_list if r.get("numero_origem")}

        recuperadas = sum(
            1 for r in finalizados
            if r.get("id_atendente") and r.get("numero_origem") in na_nums
        )

        base = total - len(em_andamento)
        taxa = round((atendidas / base * 100), 2) if base > 0 else 0

        return {"data": {
            "total": total, "atendidas": atendidas,
            "nao_atendidas": len(na_list), "recuperadas": recuperadas, "taxa": taxa,
        }}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro KPI: {e}"); raise HTTPException(500, str(e))


# ── Distribuição por Setor ────────────────────────────────────────────────────

@router.get("/ligacoes/por-setor")
async def get_ligacoes_por_setor(q: DateRangeQuery = Depends()):
    try:
        # Sem filtro de setor para mostrar todos no gráfico
        dept_map, user_map, raw = await asyncio.gather(
            asyncio.to_thread(repo.get_dept_map),
            asyncio.to_thread(repo.get_user_map),
            asyncio.to_thread(repo.fetch, q.dt_ini, q.dt_fim),
        )
        records = normalize_many(raw, dept_map, user_map)
        counts  = Counter(r["setor_nome"] for r in records if r.get("setor_nome"))
        result  = sorted(
            [{"name": k, "value": v} for k, v in counts.items()],
            key=lambda x: x["value"], reverse=True,
        )
        return {"data": result}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro por-setor: {e}"); raise HTTPException(500, str(e))


# ── Canal: WhatsApp vs PABX ──────────────────────────────────────────────────

@router.get("/ligacoes/ativo-receptivo")
async def get_ativo_receptivo(q: DateRangeQuery = Depends()):
    try:
        records  = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor)
        whatsapp = sum(1 for r in records if r["canal"] == "whatsapp")
        pabx     = len(records) - whatsapp
        return {"data": [{"name": "WhatsApp", "value": whatsapp}, {"name": "PABX", "value": pabx}]}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro canal: {e}"); raise HTTPException(500, str(e))


# ── Motivos de Contato ────────────────────────────────────────────────────────

@router.get("/ligacoes/motivos-contagem")
async def get_motivos_contagem(q: DateRangeQuery = Depends()):
    try:
        records, motivo_map = await asyncio.gather(
            _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor),
            asyncio.to_thread(build_motivo_map),
        )
        counts: Counter = Counter()
        for r in records:
            for m in r.get("motivos", []):
                mid  = m.get("idMotivo") or m.get("id", "")
                nome = motivo_map.get(mid, "Sem Motivo")
                counts[nome] += 1
        return {"data": [{"motivo": k, "quantidade": v} for k, v in counts.most_common()]}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro motivos: {e}"); raise HTTPException(500, str(e))


# ── Pico por Hora ─────────────────────────────────────────────────────────────

@router.get("/ligacoes/pico-hora")
async def get_pico_hora(q: DateRangeQuery = Depends()):
    try:
        records = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor)
        counts: Counter = Counter()
        for r in records:
            sp = to_sp(r.get("data"))
            if sp:
                counts[sp.hour] += 1
        return {"data": [{"hora": h, "quantidade": counts.get(h, 0)} for h in range(24)]}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro pico-hora: {e}"); raise HTTPException(500, str(e))


# ── FCR ───────────────────────────────────────────────────────────────────────

@router.get("/ligacoes/fcr")
async def get_fcr(q: DateRangeQuery = Depends()):
    try:
        # Busca com +7 dias para calcular re-contato
        fim_extra = (datetime.strptime(q.fim_str, "%Y-%m-%d") + timedelta(days=7)).strftime("%Y-%m-%d")
        dt_fim_extra = q.dt_fim + timedelta(days=7)
        records = await _load(q.ini_str, fim_extra, q.dt_ini, dt_fim_extra, q.setor)
        return {"data": calculate_fcr_from_records(records)}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro FCR: {e}"); raise HTTPException(500, str(e))


# ── Total Consolidado ─────────────────────────────────────────────────────────

@router.get("/ligacoes/total-consolidado")
async def get_total_consolidado(q: DateRangeQuery = Depends()):
    try:
        records  = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor)
        total    = len(records)
        whatsapp = sum(1 for r in records if r["canal"] == "whatsapp")
        return {"data": {"total": total, "whatsapp": whatsapp, "pabx": total - whatsapp}}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro total: {e}"); raise HTTPException(500, str(e))


# ── Não Atendidas + Recuperadas ───────────────────────────────────────────────

@router.get("/ligacoes/nao-atendidas-recuperadas")
async def get_nao_atendidas_recuperadas(q: DateRangeQuery = Depends()):
    try:
        records, client_map = await asyncio.gather(
            _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor),
            asyncio.to_thread(build_client_map),
        )

        def cliente_id(r: dict) -> str:
            """Identificador estável do cliente: id_user para PABX, numero para WhatsApp."""
            if r.get("canal") == "whatsapp":
                return r.get("numero_origem", "")
            return r.get("id_user", "")

        def display_numero(cid: str) -> str:
            """Resolve cid para o número de telefone registrado no sistema."""
            return client_map.get(cid, cid)

        na_list   = [r for r in records if r.get("canal") == "pabx" and not r.get("id_atendente")]
        completed = [r for r in records if r.get("status_raw") == "F" and r.get("id_atendente")]

        na_dts: dict = defaultdict(list)
        for r in na_list:
            cid = cliente_id(r)
            if cid and r.get("data"):
                na_dts[cid].append(r["data"])

        recup_map: dict = {}
        for r in completed:
            cid = cliente_id(r)
            dt  = r.get("data")
            if cid and cid in na_dts and dt:
                if any(dt > na_dt for na_dt in na_dts[cid]):
                    if cid not in recup_map or dt < recup_map[cid]["data_recuperacao"]:
                        recup_map[cid] = {
                            "numero": display_numero(cid),
                            "cid":    cid,
                            "data_na": min(na_dts[cid]),
                            "data_recuperacao": dt,
                        }

        tentativas = Counter(cliente_id(r) for r in na_list if cliente_id(r))
        nao_atendidas_out = []
        for r in na_list:
            cid   = cliente_id(r)
            tent  = tentativas.get(cid, 1)
            recup = recup_map.get(cid)
            nao_atendidas_out.append({
                "numero":           display_numero(cid),   # número de telefone do cliente
                "cid":              cid,                   # id_user — chave para o modal
                "data":             _ser(r.get("data")),
                "data_recuperacao": _ser(recup["data_recuperacao"]) if recup else None,
                "canal":            r.get("canal", "pabx"),
                "recuperado":       bool(recup),
                "tentativas":       tent,
                "critica":          tent >= 3,
            })

        nao_atendidas_out.sort(key=lambda x: x["data"] or "", reverse=True)
        recuperadas_out = sorted([
            {"numero": v["numero"], "cid": v["cid"], "data": _ser(v["data_na"]),
             "data_recuperacao": _ser(v["data_recuperacao"])}
            for v in recup_map.values()
        ], key=lambda x: x["data_recuperacao"] or "", reverse=True)

        return {"nao_atendidas": nao_atendidas_out, "recuperadas": recuperadas_out}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro NA/Recuperadas: {e}"); raise HTTPException(500, str(e))


# ── Recorrentes ───────────────────────────────────────────────────────────────

@router.get("/ligacoes/recorrentes")
async def get_recorrentes(
    q: DateRangeQuery = Depends(),
    min_tentativas: int = Query(3, ge=1, le=50),
):
    try:
        records, client_map = await asyncio.gather(
            _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor),
            asyncio.to_thread(build_client_map),
        )
        na_list  = [r for r in records if r.get("canal") == "pabx" and not r.get("id_atendente")]
        atendidos = {
            r.get("id_user", "") for r in records
            if r.get("status_raw") == "F" and r.get("id_atendente")
            and r.get("canal") == "pabx" and r.get("id_user")
        }
        counts = Counter(
            r.get("id_user", "") or r.get("numero_origem", "")
            for r in na_list
            if r.get("id_user") or r.get("numero_origem")
        )
        result = [
            {
                "numero": client_map.get(num, num),
                "tentativas": cnt,
                "recuperado": num in atendidos,
            }
            for num, cnt in counts.most_common() if cnt >= min_tentativas
        ]
        return {"data": result}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro recorrentes: {e}"); raise HTTPException(500, str(e))


# ── Heatmap NA ────────────────────────────────────────────────────────────────

@router.get("/ligacoes/heatmap-na")
async def get_heatmap_na(q: DateRangeQuery = Depends()):
    try:
        records = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor)
        na_list = [r for r in records if r["status_raw"] == "NA"]

        DIAS  = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]
        horas = [f"{h:02d}h" for h in range(24)]
        grid  = [[0] * 24 for _ in range(7)]
        for r in na_list:
            sp = to_sp(r.get("data"))
            if sp:
                grid[sp.weekday() % 7][sp.hour] += 1

        datasets = [{"label": DIAS[d], "data": grid[d]} for d in range(7) if any(grid[d])]
        return {"labels": horas, "datasets": datasets}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro heatmap: {e}"); raise HTTPException(500, str(e))


# ── Equipe: Agentes ───────────────────────────────────────────────────────────

@router.get("/equipe/agentes")
async def get_active_agents(q: DateRangeQuery = Depends()):
    try:
        records = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor)
        agents  = sorted({r["nome_agente"] for r in records if r.get("nome_agente")})
        return {"agents": agents}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro agentes: {e}"); raise HTTPException(500, str(e))


# ── Equipe: Performance ───────────────────────────────────────────────────────

@router.get("/equipe/performance")
async def get_equipe_performance(q: AgentFilterQuery = Depends()):
    try:
        records = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor)
        if q.excluded_agents:
            records = [r for r in records if r.get("nome_agente") not in q.excluded_agents]

        agentes: dict = defaultdict(lambda: {
            "total": 0, "whatsapp": 0, "pabx": 0,
            "duracao_total": 0.0, "avaliacao_sum": 0.0, "avaliacao_count": 0,
            "setor_nome": "",
        })

        for r in records:
            nome = r.get("nome_agente") or "Não Identificado"
            a = agentes[nome]
            a["total"] += 1
            a["setor_nome"] = a["setor_nome"] or r.get("setor_nome", "")
            a["duracao_total"] += r.get("duracao", 0)
            if r["canal"] == "whatsapp":
                a["whatsapp"] += 1
            else:
                a["pabx"] += 1
            for ev in r.get("evaluations", []):
                if isinstance(ev, dict):
                    likert = ev.get("likert") or {}
                    nota = likert.get("rating") if isinstance(likert, dict) else ev.get("rating")
                    if nota is not None:
                        try:
                            a["avaliacao_sum"]   += float(nota)
                            a["avaliacao_count"] += 1
                        except Exception:
                            pass

        results = []
        for nome, a in sorted(agentes.items(), key=lambda x: x[1]["total"], reverse=True):
            tma_s    = a["duracao_total"] / a["total"] if a["total"] > 0 else 0
            avg_eval = a["avaliacao_sum"] / a["avaliacao_count"] if a["avaliacao_count"] > 0 else None
            results.append({
                "nome":         nome,
                "setor":        a["setor_nome"],
                "chats":        a["whatsapp"],
                "ligacoes":     a["pabx"],
                "atendimentos": a["total"],
                "tma":          formatar_tempo_inteligente(tma_s),
                "avaliacao":    round(avg_eval, 1) if avg_eval else None,
            })
        return {"data": results}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro performance: {e}"); raise HTTPException(500, str(e))


# ── Equipe: Ranking Avaliação ─────────────────────────────────────────────────

@router.get("/equipe/ranking-avaliacao")
async def get_ranking_avaliacao(q: AgentFilterQuery = Depends()):
    try:
        records = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor)
        if q.excluded_agents:
            records = [r for r in records if r.get("nome_agente") not in q.excluded_agents]

        ratings: dict = defaultdict(list)
        for r in records:
            nome = r.get("nome_agente") or ""
            if not nome:
                continue
            for ev in r.get("evaluations", []):
                if isinstance(ev, dict):
                    likert = ev.get("likert") or {}
                    nota = likert.get("rating") if isinstance(likert, dict) else ev.get("rating")
                    if nota is not None:
                        try:
                            ratings[nome].append(float(nota))
                        except Exception:
                            pass

        result = sorted([
            {"nome": nome, "nota": round(sum(notas) / len(notas), 2), "qtd": len(notas)}
            for nome, notas in ratings.items() if notas
        ], key=lambda x: x["nota"], reverse=True)
        return {"data": result[:10]}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ranking: {e}"); raise HTTPException(500, str(e))


# ── Setores: Comparativo ──────────────────────────────────────────────────────

@router.get("/setores/comparativo")
async def get_setores_comparativo(q: DateRangeQuery = Depends()):
    try:
        records = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim)
        EXCLUIR = {"Agente Virtual", "Fluxo de Urna", "Agente Virtual - WhatsApp"}
        counts  = Counter(
            r["setor_nome"] for r in records
            if r.get("setor_nome") and r["setor_nome"] not in EXCLUIR
        )
        data = [{"setor": k or "Não Identificado", "volume": v} for k, v in counts.most_common()]
        return {"data": data}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro setores: {e}"); return {"data": []}


# ── TMA ───────────────────────────────────────────────────────────────────────

@router.get("/tma/kpis")
async def get_tma_kpis(q: AgentFilterQuery = Depends()):
    try:
        records = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor)
        if q.excluded_agents:
            records = [r for r in records if r.get("nome_agente") not in q.excluded_agents]
        duracoes = [r["duracao"] for r in records if r.get("duracao", 0) > 0]
        tma = sum(duracoes) / len(duracoes) if duracoes else 0
        return {"data": {"tma_medio": round(tma), "tme_medio": 0, "tmr_medio": 0}}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro TMA: {e}"); raise HTTPException(500, str(e))


@router.get("/tma/evolucao")
async def get_tma_evolucao(q: AgentFilterQuery = Depends()):
    try:
        records = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim)
        if q.excluded_agents:
            records = [r for r in records if r.get("nome_agente") not in q.excluded_agents]
        by_day: dict = defaultdict(list)
        for r in records:
            sp = to_sp(r.get("data"))
            if sp and r.get("duracao", 0) > 0:
                by_day[sp.strftime("%Y-%m-%d")].append(r["duracao"])
        data = [{"date": day, "tma": round(sum(v) / len(v)), "tme": 0}
                for day, v in sorted(by_day.items()) if v]
        return {"data": data}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro TMA evolução: {e}"); raise HTTPException(500, str(e))


# ── Exportar Excel ────────────────────────────────────────────────────────────

@router.get("/exportar/excel")
async def exportar_excel(q: DateRangeQuery = Depends()):
    try:
        records  = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim)
        stream   = await asyncio.to_thread(generate_excel_report_from_records, records)
        filename = f"relatorio_{q.ini_str}_{q.fim_str}.xlsx"
        return StreamingResponse(
            stream,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro Excel: {e}"); raise HTTPException(500, str(e))


# ── Modal: Detalhes de Número ─────────────────────────────────────────────────

@router.get("/ligacoes/detalhes/{numero}")
async def get_call_details(numero: str, q: DateRangeQuery = Depends()):
    try:
        dept_map, user_map, raw, client_map = await asyncio.gather(
            asyncio.to_thread(repo.get_dept_map),
            asyncio.to_thread(repo.get_user_map),
            asyncio.to_thread(repo.fetch, q.dt_ini, q.dt_fim),
            asyncio.to_thread(build_client_map),
        )
        records = normalize_many(raw, dept_map, user_map)

        # Resolve id_user via reverse lookup: telefone → id_user
        reverse_map = {v: k for k, v in client_map.items() if v}
        id_user_key = reverse_map.get(numero, numero)

        historico = sorted(
            [r for r in records
             if r.get("numero_origem") == numero or r.get("id_user") == id_user_key],
            key=lambda x: x.get("data") or datetime.min.replace(tzinfo=pytz.utc),
            reverse=True,
        )
        return {
            "numero": numero,
            "total_historico": len(historico),
            "historico": [{
                "protocolo": r.get("protocolo"),
                "canal":     r.get("canal"),
                "status":    r.get("status_raw"),
                "data":      _ser(r.get("data")),
                "fim":       _ser(r.get("fim")),
                "duracao":   round(r.get("duracao", 0)),
                "agente":    r.get("nome_agente"),
                "setor":     r.get("setor_nome"),
            } for r in historico],
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro detalhes {numero}: {e}"); raise HTTPException(500, str(e))


# ── Equipe: Pico por Hora ─────────────────────────────────────────────────────

@router.get("/equipe/pico-hora")
async def get_equipe_pico_hora(q: AgentFilterQuery = Depends()):
    """Distribuição de atendimentos por hora do dia, com suporte a excluded_agents."""
    try:
        records = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor)
        if q.excluded_agents:
            records = [r for r in records if r.get("nome_agente") not in q.excluded_agents]
        counts: Counter = Counter()
        for r in records:
            sp = to_sp(r.get("data"))
            if sp:
                counts[sp.hour] += 1
        return {"data": [{"hora": h, "quantidade": counts.get(h, 0)} for h in range(24)]}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro equipe pico-hora: {e}"); raise HTTPException(500, str(e))


# ── Equipe: Evolução Mensal ───────────────────────────────────────────────────

@router.get("/equipe/evolucao-mensal")
async def get_equipe_evolucao_mensal(q: AgentFilterQuery = Depends()):
    """
    Evolução mensal de atendimentos da equipe.
    Retorna formato Chart.js: {months: [...], datasets: [...]}.
    """
    try:
        records = await _load(q.ini_str, q.fim_str, q.dt_ini, q.dt_fim, q.setor)
        if q.excluded_agents:
            records = [r for r in records if r.get("nome_agente") not in q.excluded_agents]

        # Agrupa por mês: total, whatsapp, pabx
        by_month: dict = defaultdict(lambda: {"total": 0, "whatsapp": 0, "pabx": 0})
        for r in records:
            sp = to_sp(r.get("data"))
            if not sp:
                continue
            key = sp.strftime("%b/%y").capitalize()   # ex: "Mar/26"
            by_month[key]["total"]    += 1
            if r.get("canal") == "whatsapp":
                by_month[key]["whatsapp"] += 1
            else:
                by_month[key]["pabx"]     += 1

        # Ordena cronologicamente
        from datetime import datetime as _dt
        def month_sort_key(label: str):
            try:
                return _dt.strptime(label, "%b/%y")
            except Exception:
                return _dt.min

        months_sorted = sorted(by_month.keys(), key=month_sort_key)

        return {
            "months": months_sorted,
            "datasets": [
                {
                    "label": "Total",
                    "data": [by_month[m]["total"] for m in months_sorted],
                    "borderColor": "#3b82f6",
                    "backgroundColor": "rgba(59,130,246,0.15)",
                    "fill": True,
                },
                {
                    "label": "WhatsApp",
                    "data": [by_month[m]["whatsapp"] for m in months_sorted],
                    "borderColor": "#34d399",
                    "backgroundColor": "rgba(52,211,153,0.1)",
                    "fill": False,
                },
                {
                    "label": "PABX",
                    "data": [by_month[m]["pabx"] for m in months_sorted],
                    "borderColor": "#f87171",
                    "backgroundColor": "rgba(248,113,113,0.1)",
                    "fill": False,
                },
            ],
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro evolucao-mensal: {e}"); raise HTTPException(500, str(e))
