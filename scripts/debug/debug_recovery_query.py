import sys
import os
from datetime import datetime
from pprint import pprint

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import get_db

def debug_query():
    db = get_db()
    
    # Parametros simulados
    # O dashboard usa s_date e mig_date.
    # Vamos assumir s_date hoje cedo.
    
    s_date = datetime(2026, 2, 11, 0, 0, 0)
    mig_date = datetime(2025, 1, 1, 0, 0, 0) # Fake migration date
    
    numeros_na_new = ["61995401902"]
    
    print(f"--- Simulando Query de Recuperacao para {numeros_na_new} ---\n")
    
    match_recup = {
        "createdAt": {"$gte": s_date}, # Simplified
        "type": "INBOUND",
        "callers.finished.type": {"$exists": True, "$ne": "VIRTUAL"},
        "$or": [
            {"callers.started.value": {"$in": numeros_na_new}},
            {"currentCallers.caller.identifier.value": {"$in": numeros_na_new}}
        ]
    }
    
    print("Query:", match_recup)
    
    projection_recup = {
        "createdAt": 1, 
        "callers.started.value": 1, 
        "currentCallers.caller.identifier.value": 1, 
        "_id": 1,
        "status": 1,
        "callers.finished.type": 1
    }
    
    results = list(db.call_records.find(match_recup, projection_recup).sort("createdAt", 1))
    
    print(f"\nEncontrados: {len(results)}")
    for r in results:
        print(f"ID: {r['_id']} | Date: {r['createdAt']} | Status: {r.get('status')} | Finished: {r.get('callers', {}).get('finished', {}).get('type')}")

if __name__ == "__main__":
    debug_query()
