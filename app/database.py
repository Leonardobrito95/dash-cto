
import os
from pymongo import MongoClient
from app.config import MONGO_URI, DB_NAME

_db_client = None

def get_db():
    global _db_client
    if _db_client is None:
        try:
            print(f"Conectando ao MongoDB: {DB_NAME}...")
            _db_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
            # Test connection
            _db_client.server_info()
            print("Conexão estabelecida.")
        except Exception as e:
            print(f"Erro ao conectar ao MongoDB: {e}")
            raise e
    return _db_client[DB_NAME]

def close_db():
    global _db_client
    if _db_client:
        _db_client.close()
        _db_client = None
