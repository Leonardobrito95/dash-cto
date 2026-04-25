import sys
import os
from pprint import pprint

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import get_db
from bson import ObjectId

def inspect_call():
    db = get_db()
    c_id = "698c93a75626b3a5d1961134"
    
    print(f"--- Inspecting Call {c_id} ---")
    doc = db.call_records.find_one({"_id": ObjectId(c_id)})
    
    if doc:
        print(f"Type: {doc.get('type')}")
        print(f"Status: {doc.get('status')}")
        print(f"Created: {doc.get('createdAt')}")
        
        callers = doc.get('callers', {})
        print(f"Started Value: {callers.get('started', {}).get('value')}")
        print(f"Finished Type: {callers.get('finished', {}).get('type')}")
        
        current = doc.get('currentCallers', {})
        print(f"Current Caller ID: {current.get('caller', {}).get('identifier', {}).get('value')}")
    else:
        print("Doc not found")

if __name__ == "__main__":
    inspect_call()
