import sys
import os
from pprint import pprint

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import get_db

def analyze_number():
    db = get_db()
    target_number = '61981386248'
    
    print(f"--- Fichas da tabela 'call_records' para: {target_number} ---\n")
    
    # Query inspired by user request
    query = {
        'callers.started.value': target_number
    }
    
    records = list(db.call_records.find(query).sort("createdAt", 1))
    
    if not records:
        print("Nenhum registro encontrado.")
        return

    print(f"Total encontrados: {len(records)}\n")

    for doc in records:
        c_id = doc.get("_id")
        created = doc.get("createdAt")
        status_tech = doc.get("status")
        finished_type = doc.get("callers", {}).get("finished", {}).get("type")
        customer_service_id = doc.get("customerService")
        
        # Check Linked Atendimento
        atend_status = "N/A"
        atend_info = "Sem atendimento vinculado"
        atend_agent = None
        
        if customer_service_id:
            atend = db.atendimentos.find_one({"_id": customer_service_id})
            if atend:
                atend_status = atend.get("status")
                atend_agent = atend.get("id_atendente")
                atend_info = f"Atendimento ID: {atend.get('_id')} | Status: {atend_status} | Agent: {atend_agent}"
        
        # Logic to determine "Answered" vs "Missed"
        # 1. Tech Success
        tech_success = (status_tech == "COMPLETED" and finished_type != "VIRTUAL")
        
        # 2. Business Success (Linked Atendimento is Valid AND has Agent)
        # Assuming F=Finished, A=Active are success.
        # NEW RULE: Must have id_atendente (Human)
        business_success = (atend_status in ["F", "A", "T"] and atend_agent is not None)
        
        if tech_success or business_success:
            classification = "✅ ATENDIDA"
        else:
            classification = "❌ NA" # Short for Table
            
        # Summary Row
        # Time | Tech Status | Agent | Class
        time_str = created.strftime("%H:%M:%S") if created else "N/A"
        agent_str = "YES" if atend_agent else "NO"
        
        print(f"{time_str} | {status_tech[:7]} | {agent_str} | {classification} | ID: {c_id}")

    print("\n--------------------------------------------------")

if __name__ == "__main__":
    analyze_number()
