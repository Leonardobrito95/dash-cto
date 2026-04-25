import sys
import os
from pprint import pprint

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import get_db
from bson import ObjectId

def resolve_sectors():
    db = get_db()
    
    sector_ids = [
        "5bf73d1d186f7d2b0d647a61", # Found in OPA...232 (Answered) and OPA...260 (Missed)
        "614df007aeb48522ce5a8526"  # Found in OPA...228, ...204 (Missed)
    ]
    
    print("--- Resolvendo IDs de Setores ---\n")
    
    for s_id in sector_ids:
        try:
            doc = db.departamentos.find_one({"_id": ObjectId(s_id)})
            name = doc.get("nome") if doc else "NÃO ENCONTRADO"
            print(f"ID: {s_id} -> Nome: {name}")
        except Exception as e:
            print(f"ID: {s_id} -> Erro: {e}")

if __name__ == "__main__":
    resolve_sectors()
