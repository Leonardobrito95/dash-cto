"""
Core Logic
==========
Helpers de data, normalização e cálculos de negócio.
Os dados em massa vêm da OPA Suite API (via opa_client.py).
"""

from datetime import datetime, timedelta
from typing import List, Optional, Tuple
from fastapi import HTTPException
import logging
import pytz

logger = logging.getLogger("dashboard")

# Fuso horário padrão
SP_TZ = pytz.timezone("America/Sao_Paulo")


# ── Data helpers ──────────────────────────────────────────────────────────────

def parse_date_range(start_str: str, end_str: str) -> Tuple[str, str, datetime, datetime]:
    """
    Converte strings ISO em objetos datetime e strings YYYY-MM-DD para a API.
    Retorna: (data_ini_str, data_fim_str, dt_ini, dt_fim)
    """
    try:
        dt_ini = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
        dt_fim = datetime.fromisoformat(end_str.replace("Z", "+00:00"))

        if dt_fim.hour == 0 and dt_fim.minute == 0 and dt_fim.second == 0:
            dt_fim = dt_fim.replace(hour=23, minute=59, second=59, microsecond=999999)

        if (dt_fim - dt_ini).days > 120:
            raise HTTPException(status_code=400, detail="Intervalo máximo: 4 meses.")

        ini_str = dt_ini.strftime("%Y-%m-%d")
        fim_str = dt_fim.strftime("%Y-%m-%d")
        return ini_str, fim_str, dt_ini, dt_fim

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Data inválida: {e}")
        raise HTTPException(status_code=422, detail="Formato de data inválido (ISO requerido)")


def to_sp(dt) -> Optional[datetime]:
    """Converte datetime para horário de São Paulo."""
    if not dt:
        return dt
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt.replace("Z", "+00:00"))
        except Exception:
            return dt
    if not dt.tzinfo:
        dt = pytz.utc.localize(dt)
    return dt.astimezone(SP_TZ)


def parse_dt(value) -> Optional[datetime]:
    """Converte string ISO ou datetime em datetime aware UTC."""
    if not value:
        return None
    if isinstance(value, datetime):
        if not value.tzinfo:
            return pytz.utc.localize(value)
        return value
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception:
        return None


# ── Setor helpers ─────────────────────────────────────────────────────────────

def get_setor_list(setor_filter: str) -> list:
    """Mapeia filtros de setor em nomes reais de departamento."""
    MAPPING = {
        "centro_solucao": ["03 - ⚙️ Suporte", "02 - 🎧 SAC"],
        "comercial":      ["01 - 🛒 Vendas",   "04 - 🚀 Upgrade"],
    }
    return MAPPING.get(setor_filter, [setor_filter])


# ── Normalização de registros da OPA API ─────────────────────────────────────

def normalize_opa_atendimento(record: dict, dept_map: dict, user_map: dict) -> dict:
    """
    Normaliza um registro de atendimento da OPA API para o schema interno.

    API fields:
      _id, id_atendente, setor (dept id), status (F/A/T/NA),
      canal (whatsapp/pabx), date (ISO abertura), fim (ISO encerramento),
      origem {tipo}, motivos[], tags[], evaluations[], protocolo
    """
    setor_id   = record.get("setor") or ""
    atendente_id = record.get("id_atendente") or ""

    dt_abertura = parse_dt(record.get("date"))
    dt_fim      = parse_dt(record.get("fim"))

    # Duração em segundos
    duracao = 0
    if dt_abertura and dt_fim:
        duracao = max(0, (dt_fim - dt_abertura).total_seconds())

    # Tipo (OPA usa apenas atendimentos — não distingue INBOUND/OUTBOUND no campo)
    # origem.tipo pode ser "E" (INBOUND) ou "S" (OUTBOUND) herança do legado
    origem = record.get("origem") or {}
    tipo_raw = origem.get("tipo", "")
    tipo = "OUTBOUND" if tipo_raw in ("S", "OUTBOUND") else "INBOUND"

    # Status normalizado
    status_raw = record.get("status", "")
    if status_raw in ("F", "T"):
        status = "COMPLETED"
    elif status_raw in ("NA",):
        status = "FAILED"
    else:
        status = "IN_PROGRESS"  # A = em andamento

    # Número de origem do cliente:
    # - WhatsApp/Instagram: "5561984852699@c.us" → strip "@..."
    # - PABX: OPA não expõe o número do chamador. canal_cliente é um timestamp
    #         float SIP e canal_id é o tronco (compartilhado por todas as chamadas).
    #         Usamos protocolo como identificador único para exibição.
    canal_cliente = record.get("canal_cliente", "") or ""
    canal_id      = record.get("canal_id", "") or ""
    canal_raw     = record.get("canal", "")
    protocolo_raw = record.get("protocolo", "") or ""
    id_user       = record.get("id_user", "") or ""

    if "@" in canal_cliente:
        # WhatsApp / Instagram format: "5561984852699@c.us"
        numero_origem = canal_cliente.split("@")[0]
    elif canal_raw == "pabx":
        # PABX: sem número de telefone disponível — usar protocolo para exibição
        # e id_user para tentar cruzar "Recuperadas" (se o mesmo cliente voltar)
        numero_origem = protocolo_raw or canal_id
    else:
        numero_origem = canal_cliente

    return {
        "_id":           record.get("_id"),
        "protocolo":     record.get("protocolo"),
        "tipo":          tipo,
        "status":        status,
        "status_raw":    status_raw,
        "canal":         canal_raw or "pabx",
        "data":          dt_abertura,
        "fim":           dt_fim,
        "duracao":       duracao,
        "numero_origem": numero_origem,
        "canal_id":      canal_id,
        "id_user":       id_user,          # cliente (estável para PABX)
        "setor_id":      setor_id,
        "setor_nome":    dept_map.get(setor_id, "Sem Setor"),
        "id_atendente":  atendente_id,
        "nome_agente":   user_map.get(atendente_id, ""),
        "motivos":       record.get("motivos", []),
        "tags":          record.get("tags", []),
        "evaluations":   record.get("evaluations", []),
    }


def normalize_many(records: list, dept_map: dict, user_map: dict) -> list:
    """Normaliza uma lista de registros OPA."""
    return [normalize_opa_atendimento(r, dept_map, user_map) for r in records]


# ── Filtragem em memória por setor ────────────────────────────────────────────

def filter_by_setor(records: list, setor: Optional[str]) -> list:
    """Filtra registros normalizados pelo nome do setor."""
    if not setor or setor in (None, "null", "todos"):
        return records
    names = get_setor_list(setor)
    return [r for r in records if r.get("setor_nome") in names]


def filter_in_date_range(records: list, dt_ini: datetime, dt_fim: datetime) -> list:
    """Filtra registros cujo campo 'data' (datetime aware) está dentro do range."""
    if dt_ini.tzinfo is None:
        dt_ini = pytz.utc.localize(dt_ini)
    if dt_fim.tzinfo is None:
        dt_fim = pytz.utc.localize(dt_fim)

    result = []
    for r in records:
        dt = r.get("data")
        if not dt:
            continue
        if not dt.tzinfo:
            dt = pytz.utc.localize(dt)
        if dt_ini <= dt <= dt_fim:
            result.append(r)
    return result


# ── Cálculos de negócio ────────────────────────────────────────────────────────

def calculate_fcr_from_records(records: list) -> dict:
    """
    FCR (First Contact Resolution) calculado em memória.
    Base: atendimentos COMPLETED de WhatsApp (onde o numero_origem é o número real do cliente).
    PABX é excluído pois a API OPA não expõe o número do chamador — o campo
    numero_origem fica com o protocolo (único por chamada) e isso inflaria o FCR.
    Sucesso: mesmo canal_cliente não abriu novo atendimento em até 7 dias.
    """
    # Só WhatsApp tem número de cliente confiável
    completed = [
        r for r in records
        if r["status"] == "COMPLETED"
        and r["canal"] == "whatsapp"
        and r.get("numero_origem")
    ]
    if not completed:
        return {"fcr_percent": 0, "resolvidos_primeiro_contato": 0, "total_finalizados": 0}

    # Mapa: numero_whatsapp -> lista de todas as datas (somente WhatsApp)
    from collections import defaultdict
    todas: dict = defaultdict(list)
    for r in records:
        if r.get("canal") == "whatsapp" and r.get("numero_origem") and r.get("data"):
            todas[r["numero_origem"]].append(r["data"])

    fcr_count = 0
    for r in completed:
        num = r.get("numero_origem")
        dt  = r.get("data")
        if not num or not dt:
            continue

        # Verificar se existiu outra chamada do mesmo número nos 7 dias seguintes
        limite = dt + timedelta(days=7)
        has_repeat = any(
            other_dt > dt and other_dt <= limite
            for other_dt in todas.get(num, [])
            if other_dt != dt
        )
        if not has_repeat:
            fcr_count += 1

    total = len(completed)
    pct = round((fcr_count / total) * 100, 1) if total > 0 else 0
    return {
        "fcr_percent": pct,
        "resolvidos_primeiro_contato": fcr_count,
        "total_finalizados": total,
    }


def formatar_tempo_inteligente(segundos: float) -> str:
    """Formata segundos em HH:MM:SS."""
    if not segundos or segundos <= 0:
        return "00:00"
    seg = int(segundos)
    dias = seg // 86400
    seg %= 86400
    h = seg // 3600
    seg %= 3600
    m = seg // 60
    s = seg % 60
    if dias > 0:
        return f"{dias}d {h:02d}:{m:02d}:{s:02d}"
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


# ── Excel export ──────────────────────────────────────────────────────────────

def generate_excel_report_from_records(records: list):
    """Gera arquivo Excel a partir de registros OPA normalizados."""
    import pandas as pd
    from io import BytesIO

    rows = []
    for r in records:
        rows.append({
            "Protocolo": r.get("protocolo"),
            "Data":      r.get("data"),
            "Canal":     r.get("canal"),
            "Status":    r.get("status_raw"),
            "Agente":    r.get("nome_agente"),
            "Setor":     r.get("setor_nome"),
            "Número":    r.get("numero_origem"),
            "Duração (s)": round(r.get("duracao", 0)),
        })

    df = pd.DataFrame(rows)
    if not df.empty and "Data" in df.columns:
        df["Data"] = pd.to_datetime(df["Data"], utc=True).dt.tz_convert("America/Sao_Paulo").dt.tz_localize(None)

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Atendimentos", index=False)
        if not df.empty:
            piv = df.pivot_table(
                index="Setor", columns="Status", values="Protocolo",
                aggfunc="count", fill_value=0
            )
            piv.to_excel(writer, sheet_name="Volumetria")
    output.seek(0)
    return output
