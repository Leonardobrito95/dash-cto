
from app.database import get_db

db = get_db()
collections = ["call_records", "voip_ligacoes", "atendimentos"]

print("=== Índices Atuais ===")
for col_name in collections:
    print(f"\nColeção: {col_name}")
    indexes = db[col_name].index_information()
    for name, info in indexes.items():
        print(f"  - {name}: {info['key']}")
