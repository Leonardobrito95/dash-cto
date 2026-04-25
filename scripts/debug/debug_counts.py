
from app.database import get_db
from app.core.logic import query_calls_hybrid, filter_calls_by_sector, MIGRATION_DATE
from datetime import datetime, timedelta

db = get_db()
end = datetime.now()
start = end - timedelta(days=7)

print(f"Debug de Contagens: {start} ate {end}")

# 1. Total Raw Inbound Calls (sem filtro setor)
calls_raw = query_calls_hybrid(db, start, end, filters={"tipo": "INBOUND"})
print(f"Total RAW Inbound Calls: {len(calls_raw)}")

# 2. Total Inbound FAILED (sem filtro setor)
calls_failed = [c for c in calls_raw if c["status"] == "FAILED"]
print(f"Total RAW FAILED Inbound Calls: {len(calls_failed)}")

# 3. Simulate Sector Filtering (Suporte + SAC usually)
# User likely viewing "Todos" or a specific sector.
# Let's try filtering for a known sector
sectors = list(db.departamentos.find({}, {"nome": 1}))
print("Setores encontrados:", [s['nome'] for s in sectors])

# Filter by ANY valid sector (simulate 'dropping calls without sector')
calls_with_sector = filter_calls_by_sector(db, calls_raw, "todos") # 'todos' assumes getting mapped sectors? No, 'todos' returns all.
# wait, 'todos' inside filter_calls_by_sector returns list as is.

# Let's manually check how many have id_atendimento
calls_with_atend = [c for c in calls_raw if c.get("id_atendimento")]
print(f"Calls com id_atendimento: {len(calls_with_atend)}")
print(f"Calls SEM id_atendimento: {len(calls_raw) - len(calls_with_atend)}")

# 4. Check my manual query logic
match_na = {
    "createdAt": {"$gte": max(start, MIGRATION_DATE), "$lte": end},
    "type": "INBOUND",
    "$or": [
        {"status": "FAILED"},
        {"callers.finished.type": "VIRTUAL"},
        {"callers.finished.type": {"$exists": False}}
    ]
}
manual_na = list(db.call_records.find(match_na))
print(f"Manual Query NA Result: {len(manual_na)}")
