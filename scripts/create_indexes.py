"""
Script para criar índices otimizados no MongoDB
Melhora significativamente a performance das consultas
"""

from pymongo import MongoClient, ASCENDING, DESCENDING
from datetime import datetime

def create_indexes():
    """Cria índices para otimizar consultas do dashboard"""
    
    print("Conectando ao MongoDB...")
    client = MongoClient("mongodb://localhost:27017/")
    db = client["callcenter"]
    
    print("\n=== Criando Índices na Coleção 'atendimentos' ===\n")
    
    # Índice 1: createdAt (usado em todas as consultas de intervalo de datas)
    print("1. Criando índice em 'createdAt'...")
    db.atendimentos.create_index([("createdAt", ASCENDING)], background=True)
    print("   ✓ Índice criado")
    
    # Índice 2: setor + createdAt (filtros por setor)
    print("2. Criando índice composto 'setor + createdAt'...")
    db.atendimentos.create_index([
        ("setor", ASCENDING),
        ("createdAt", ASCENDING)
    ], background=True)
    print("   ✓ Índice criado")
    
    # Índice 3: canal + createdAt (separar WhatsApp/PABX)
    print("3. Criando índice composto 'canal + createdAt'...")
    db.atendimentos.create_index([
        ("canal", ASCENDING),
        ("createdAt", ASCENDING)
    ], background=True)
    print("   ✓ Índice criado")
    
    # Índice 4: canal_cliente + createdAt (cálculo de FCR)
    print("4. Criando índice composto 'canal_cliente + createdAt'...")
    db.atendimentos.create_index([
        ("canal_cliente", ASCENDING),
        ("createdAt", ASCENDING)
    ], background=True)
    print("   ✓ Índice criado")
    
    # Índice 5: status + createdAt (filtrar finalizados para FCR)
    print("5. Criando índice composto 'status + createdAt'...")
    db.atendimentos.create_index([
        ("status", ASCENDING),
        ("createdAt", ASCENDING)
    ], background=True)
    print("   ✓ Índice criado")
    
    # Índice 6: motivos.idMotivo (agregação de motivos)
    print("6. Criando índice em 'motivos.idMotivo'...")
    db.atendimentos.create_index([("motivos.idMotivo", ASCENDING)], background=True)
    print("   ✓ Índice criado")
    
    print("\n=== Verificando Índices Criados ===\n")
    indexes = list(db.atendimentos.list_indexes())
    for idx in indexes:
        print(f"- {idx['name']}: {idx.get('key', {})}")
    
    print(f"\n✅ Total de índices: {len(indexes)}")
    print("✅ Otimização de índices concluída!")
    
    client.close()

if __name__ == "__main__":
    try:
        create_indexes()
    except Exception as e:
        print(f"\n❌ Erro ao criar índices: {e}")
        import traceback
        traceback.print_exc()
