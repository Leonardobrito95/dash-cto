import sys
import os
from pprint import pprint

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import get_db

def list_departments():
    db = get_db()
    print("--- Departamentos ---")
    for doc in db.departamentos.find():
        print(f"ID: {doc['_id']} | Nome: {doc['nome']}")

if __name__ == "__main__":
    list_departments()
