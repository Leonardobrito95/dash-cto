import sys
import os
from pprint import pprint

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import get_db
from app.core.logic import filter_calls_by_sector, get_setor_list

def verify_filter():
    db = get_db()
    
    # Calls identified previously
    # ...260 (Suporte) -> ID: 698c82b7cfc15a317c2f9ea0
    # ...228 (Retenção) -> ID: 698c805ccfc15a317c2f8be4
    
    calls_to_check = [
        {"id_atendimento": "698c82b7cfc15a317c2f9ea0", "note": "OPA...260 (Suporte)"},
        {"id_atendimento": "698c805ccfc15a317c2f8be4", "note": "OPA...228 (Retenção)"}
    ]
    
    # Convert string IDs to whatever format filter uses (likely string or ObjectId depending on pipeline)
    # The filter function uses reverse lookup on 'atendimentos'.
    # IMPORTANT: The filter function in logic.py expects 'id_atendimento' to be used to find proper _id
    # But in dashboard.py we cast them to string for JSON.
    # But wait, dashboard.py calls filter BEFORE casting to string?
    # NO. In dashboard.py:
    #   nao_atendidas_list = filter_calls_by_sector(db, nao_atendidas_list, setor)
    #   ...
    #   item["id_atendimento"] = str(item["id_atendimento"]) # Later
    
    # So valid IDs should be ObjectId if they come from Mongo.
    from bson import ObjectId
    for c in calls_to_check:
        c["id_atendimento"] = ObjectId(c["id_atendimento"])
        
    filters_to_test = [
        "03 - ⚙️ Suporte",
        "02 - 🎧 SAC",
        "05 - 🤔 Retenção",
        "centro_solucao"
    ]
    
    print("--- Verificação de Filtros ---\n")
    
    for f in filters_to_test:
        print(f"Testing Filter: '{f}'")
        print(f"Mapped to: {get_setor_list(f)}")
        
        filtered = filter_calls_by_sector(db, calls_to_check, f)
        
        found_notes = [c["note"] for c in filtered]
        print(f"Results: {found_notes}\n")

if __name__ == "__main__":
    verify_filter()
