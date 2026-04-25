import sys
import os
sys.path.append(os.getcwd())
from app.database import get_db
from bson import ObjectId
import json
import datetime as dt

def serialize(obj):
    if isinstance(obj, ObjectId):
        return str(obj)
    if isinstance(obj, dt.datetime):
        return obj.isoformat()
    return str(obj)

db = get_db()

# Protocolo suspeito da imagem
protocolo = "OPA20261238128"
numero_historico = "61984236817"

# collections = get_call_collections(db, end_date=dt.datetime.now())


print(f"--- Investigando Protocolo: {protocolo} ---")
atend = db.atendimentos.find_one({"protocolo": protocolo})
if not atend:
    print("Protocolo não encontrado")
else:
    print(f"ID Atendimento: {atend['_id']}")
    print(f"Data: {atend.get('date')}")
    print(f"Status: {atend.get('status')}")
    # Tentar achar o número no atendimento
    print(f"Dados do Atendimento: {json.dumps(atend, default=serialize, indent=2)}")

    atend_id = atend["_id"]

    print(f"\n--- Procurando chamadas com customerService = {atend_id} ---")
    calls = list(db.call_records.find({"customerService": atend_id}))
    print(f"Encontradas {len(calls)} chamadas na call_records")
    
    for c in calls:
        print(f"\nChamada ID: {c.get('_id')}")
        print(f"Data: {c.get('createdAt')}")
        print(f"Callers: {json.dumps(c.get('callers'), default=serialize)}")
        print(f"CurrentCallers: {json.dumps(c.get('currentCallers'), default=serialize)}")
        
        # Verificar se o número do histórico está nesta chamada
        found = False
        # import str
        c_str = str(c)
        if numero_historico in c_str:
            print(f" ALERTA: Número {numero_historico} ENCONTRADO nesta chamada!")
        else:
            print(f" Número {numero_historico} NÃO encontrado nesta chamada.")

