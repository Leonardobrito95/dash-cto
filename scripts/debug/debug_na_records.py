import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import get_db
from datetime import datetime
import pymongo
from bson import ObjectId

db = get_db()

# Target Time: 2026-02-11 10:44 - 10:46 UTC
start_date = datetime.fromisoformat("2026-02-11T10:44:00")
end_date = datetime.fromisoformat("2026-02-11T10:47:00")

print(f"Searching call_records between {start_date} and {end_date}...")

cursor = db.call_records.find({
    "createdAt": {"$gte": start_date, "$lte": end_date}
})

for doc in cursor:
    print("-" * 50)
    print(f"ID: {doc.get('_id')}")
    print(f"Type: {doc.get('type')}")
    print(f"Created: {doc.get('createdAt')}")
    
    callers = doc.get('callers', {})
    started = callers.get('started', {})
    finished = callers.get('finished', {})
    current = doc.get('currentCallers', {})
    
    print(f"Started Value (Number): {started.get('value')}")
    print(f"Identifier Value: {current.get('caller', {}).get('identifier', {}).get('value')}")
    print(f"Finished Type: {finished.get('type')}")
    print(f"Status: {doc.get('status')}")
    print(f"CustomerService (Atendimento ID): {doc.get('customerService')}")
    
    # Try to find associated Atendimento to check User
    if doc.get('customerService'):
        atend = db.atendimentos.find_one({"_id": doc.get('customerService')})
        if atend:
            print(f" -> Atendimento Found. Canal: {atend.get('canal')}")
            print(f" -> Canal Cliente: {atend.get('canal_cliente')}")
            print(f" -> ID User: {atend.get('id_user')}")
            
            if atend.get('id_user'):
                 user = db.usuarios.find_one({"_id": atend.get('id_user')})
                 if user:
                     print(f" -> User Name: {user.get('nome')}")
                     print(f" -> User Phones: {user.get('telefone')}, {user.get('celular')}")
