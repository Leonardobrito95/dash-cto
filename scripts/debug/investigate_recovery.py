import sys
import os
from pprint import pprint
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import get_db

def investigate_recovery():
    db = get_db()
    target_number = '61995401902'
    target_protocol = 'OPA20261235440'
    
    print(f"--- Investigando Recuperação: {target_number} ---\n")
    
    # 1. Buscar Chamadas (Call Records) do numero
    print(">>> CALL RECORDS (Ultimas 24h)")
    records = list(db.call_records.find({
        'callers.started.value': target_number
    }).sort("createdAt", 1))
    
    for r in records:
        print(f"ID: {r.get('_id')} | Data: {r.get('createdAt')} | Status: {r.get('status')} | Finished: {r.get('callers', {}).get('finished', {}).get('type')}")
        
    print("\n>>> ATENDIMENTO DE RECUPERAÇÃO (Protocolo)")
    atend = db.atendimentos.find_one({"protocolo": target_protocol})
    if atend:
        print(f"ID: {atend.get('_id')}")
        print(f"Data Criacao: {atend.get('createdAt')}")
        print(f"Data Final: {atend.get('data_finalizacao')}")
        print(f"Status: {atend.get('status')}")
        print(f"ID Atendente: {atend.get('id_atendente')}")
        print(f"Origem/Numero: {atend.get('origem')}")
        
        # Check if number matches
        origem = atend.get('origem', {})
        val = origem.get('valor') if isinstance(origem, dict) else origem
        print(f"Numero no Atendimento: {val}")
        
        # Check User
        if atend.get('id_atendente'):
            user = db.usuarios.find_one({"_id": atend.get('id_atendente')})
            print(f"Nome Agente: {user.get('nome') if user else 'Unknown'}")
            
    else:
        print("❌ Protocolo não encontrado.", flush=True)
        return

    # Check Reverse Link: Any call record linked to this atendimento?
    print(f"\n>>> VINCULO REVERSO (Call Records -> Atendimento {atend['_id']})", flush=True)
    linked_calls = list(db.call_records.find({"customerService": atend["_id"]}))
    
    if linked_calls:
        print(f"Encontrados {len(linked_calls)} registros vinculados.", flush=True)
        for lc in linked_calls:
            print(f"ID Call: {lc.get('_id')}", flush=True)
            print(f"Type: {lc.get('type')}", flush=True)
            
            # Extract number safely
            started_val = lc.get('callers', {}).get('started', {}).get('value')
            caller_val = lc.get('currentCallers', {}).get('caller', {}).get('identifier', {}).get('value')
            
            print(f"Started Value: {started_val}", flush=True)
            print(f"Identifier Value: {caller_val}", flush=True)
            print(f"Created: {lc.get('createdAt')}", flush=True)
    else:
        print("Nenhum call_record vinculado a este atendimento.", flush=True)
