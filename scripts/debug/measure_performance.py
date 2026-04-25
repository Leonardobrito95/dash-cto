
import asyncio
import time
from app.routers.dashboard import get_nao_atendidas_recuperadas, get_ligacoes_kpis
from app.core.logic import calculate_fcr
from app.database import get_db

async def measure():
    db = get_db()
    start_str = "2026-02-02 00:00:00"
    end_str = "2026-02-09 23:59:59"
    setor = "centro_solucao"
    
    print(f"=== Benchmark Performance ({start_str} a {end_str}) ===")
    
    # 1. KPIs
    t0 = time.time()
    await get_ligacoes_kpis(start_str, end_str, setor)
    t1 = time.time()
    print(f"KPIs: {t1-t0:.4f}s")
    
    # 2. Listas NA/Recuperadas (OTIMIZADO)
    t0 = time.time()
    res = await get_nao_atendidas_recuperadas(start_str, end_str, setor)
    t1 = time.time()
    count = len(res["nao_atendidas"])
    print(f"Listas NA ({count} items): {t1-t0:.4f}s")
    
    # 3. FCR
    t0 = time.time()
    # FCR usa query_calls_hybrid que foi otimizado
    s, e = start_str, end_str # Mock date parsing
    # calculate_fcr precisa de datetime objects, vou simplificar chamando o logic direto se possivel ou simular
    # Melhor chamar via endpoint se possivel, mas aqui vou invocar logic.query_calls_hybrid indiretamente
    # Vou usar o endpoint fcr se tivesse acesso facil, mas vou invocar via logic mock
    from datetime import datetime
    s_dt = datetime.fromisoformat(start_str)
    e_dt = datetime.fromisoformat(end_str)
    calculate_fcr(db, s_dt, e_dt, setor)
    t1 = time.time()
    print(f"FCR Logic: {t1-t0:.4f}s")

if __name__ == "__main__":
    asyncio.run(measure())
