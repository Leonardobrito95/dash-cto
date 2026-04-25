
from app.database import get_db
import pymongo

db = get_db()
print("Criando índices de performance...")

# 1. call_records (Coleção Nova - Crítica)
# Usada em: kpis, listas, fcr, pico-hora
print("- Index call_records")
db.call_records.create_index([("createdAt", pymongo.ASCENDING)])
db.call_records.create_index([("createdAt", pymongo.ASCENDING), ("type", pymongo.ASCENDING)])
db.call_records.create_index([("callers.finished.type", pymongo.ASCENDING)])
db.call_records.create_index([("callers.started.value", pymongo.ASCENDING)]) # Para FCR/Busca por Origem
db.call_records.create_index([("customerService", pymongo.ASCENDING)]) # Para filtro de setor

# 2. voip_ligacoes (Coleção Antiga)
print("- Index voip_ligacoes")
db.voip_ligacoes.create_index([("date", pymongo.ASCENDING)])
db.voip_ligacoes.create_index([("date", pymongo.ASCENDING), ("tipo", pymongo.ASCENDING), ("status", pymongo.ASCENDING)])
db.voip_ligacoes.create_index([("de", pymongo.ASCENDING)]) # Para FCR/Busca por Origem
db.voip_ligacoes.create_index([("idAtendimento", pymongo.ASCENDING)])

# 3. atendimentos (Para lookup de setor)
print("- Index atendimentos")
db.atendimentos.create_index([("setor", pymongo.ASCENDING)])
db.atendimentos.create_index([("createdAt", pymongo.ASCENDING)])

print("✅ Índices criados com sucesso!")
