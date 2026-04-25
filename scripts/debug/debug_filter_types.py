
from app.database import get_db
from bson import ObjectId

db = get_db()

# 1. Pegar um ID de atendimento real
atendimento = db.atendimentos.find_one({"setor": {"$exists": True}})
if not atendimento:
    print("Nenhum atendimento encontrado.")
    exit()

real_id = atendimento["_id"]
print(f"ID Real (tipo): {type(real_id)} - {real_id}")

# 2. Tentar Buscar passando STRING
str_id = str(real_id)
found_str = list(db.atendimentos.find({"_id": str_id}))
print(f"Busca por String: {len(found_str)} encontrados")

# 3. Tentar Buscar passando OBJECTID
found_obj = list(db.atendimentos.find({"_id": real_id}))
print(f"Busca por ObjectId: {len(found_obj)} encontrados")

# 4. Tentar Aggregation com $in
pipeline_str = [{"$match": {"_id": {"$in": [str_id]}}}]
agg_str = list(db.atendimentos.aggregate(pipeline_str))
print(f"Aggregate $in String: {len(agg_str)}")

pipeline_obj = [{"$match": {"_id": {"$in": [real_id]}}}]
agg_obj = list(db.atendimentos.aggregate(pipeline_obj))
print(f"Aggregate $in ObjectId: {len(agg_obj)}")
