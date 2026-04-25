import sys
import os
import traceback
from datetime import datetime

# Force flush on print
import functools
print = functools.partial(print, flush=True)

print("Starting safe script...")

try:
    # Add project root to path
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    print(f"Path added. Importing get_db...")
    
    from app.database import get_db
    print("get_db imported.")
    
    def investigate_recovery():
        print("Connecting to DB...")
        try:
            db = get_db()
            print("DB Connected.")
        except Exception as e:
            print(f"DB Connection Failed: {e}")
            return

        target_number = '61995401902'
        target_protocol = 'OPA20261235440'
        
        print(f"--- Investigando Recuperação: {target_number} ---")
        
        # 1. Buscar Chamadas (Call Records) do numero
        print(">>> CALL RECORDS (Ultimas 24h)")
        records = list(db.call_records.find({
            'callers.started.value': target_number
        }).sort("createdAt", 1))
        
        print(f"Found {len(records)} records.")
        
        for r in records:
            print(f"ID: {r.get('_id')} | Data: {r.get('createdAt')} | Status: {r.get('status')}")
            
        print("\n>>> ATENDIMENTO DE RECUPERAÇÃO (Protocolo)")
        atend = db.atendimentos.find_one({"protocolo": target_protocol})
        
        if atend:
            print(f"ID: {atend.get('_id')}")
            print(f"Data Criacao: {atend.get('createdAt')}")
            print(f"Origem/Numero: {atend.get('origem')}")
            
            # Check Reverse Link
            print(f"\n>>> VINCULO REVERSO (Call Records -> Atendimento {atend['_id']})")
            linked_calls = list(db.call_records.find({"customerService": atend["_id"]}))
            
            if linked_calls:
                print(f"Encontrados {len(linked_calls)} registros vinculados.")
                for lc in linked_calls:
                   print(f"ID Call: {lc.get('_id')}")
                   started_val = lc.get('callers', {}).get('started', {}).get('value')
                   caller_val = lc.get('currentCallers', {}).get('caller', {}).get('identifier', {}).get('value')
                   print(f"Started Value: {started_val}")
                   print(f"Identifier Value: {caller_val}")
            else:
                print("Nenhum call_record vinculado a este atendimento.")
                
        else:
            print("❌ Protocolo não encontrado.")

    if __name__ == "__main__":
        print("Running main function...")
        investigate_recovery()
        print("Done.")

except Exception as e:
    print("CRITICAL ERROR IN SCRIPT:")
    traceback.print_exc()
