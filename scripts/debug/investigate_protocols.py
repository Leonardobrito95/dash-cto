import sys
import os
from pprint import pprint

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import get_db

def investigate_protocols():
    db = get_db()
    
    # Protocolos informados pelo usuário
    answered_protocol = "OPA20261235232"
    unanswered_protocols = ["OPA20261235260", "OPA20261235228", "OPA20261235204"]
    
    all_protocols = [answered_protocol] + unanswered_protocols
    
    print(f"--- Investigando Protocolos ---\n")
    
    # Buscar por 'protocolo' na collection 'atendimentos'
    # Se 'protocolo' não for o campo, tentar '_id' ou outros identificadores se OPA... for string
    # Assumindo que OPA... é o campo 'protocolo'.
    
    cursor = db.atendimentos.find({"protocolo": {"$in": all_protocols}})
    results = list(cursor)
    
    if not results:
        print("Nenhum protocolo encontrado com esses IDs. Verificando se são _id ou outro campo...")
        # Fallback check - maybe user meant something else? But 'OPA' usually implies a string protocol field.
        pass

    results_map = {doc['protocolo']: doc for doc in results}

    for proto in all_protocols:
        doc = results_map.get(proto)
        print(f"\n{'='*20} {proto} ({'ANSWERED' if proto == answered_protocol else 'MISSED'}) {'='*20}")
        
        if not doc:
            print("❌ Documento não encontrado no MongoDB.")
            continue
            
        # Clean Print
        print(f"ID: {doc.get('_id')}")
        print(f"Status: {doc.get('status')}")
        print(f"ID Atendente: {doc.get('id_atendente')}")
        
        # Check User Name if Agent ID exists
        agent_name = "N/A"
        if doc.get('id_atendente'):
            user = db.usuarios.find_one({"_id": doc.get('id_atendente')})
            if user:
                agent_name = user.get("nome", "Unknown")
        print(f"Nome Atendente: {agent_name}")
        
        print(f"Data Criação: {doc.get('createdAt')}")
        print(f"Data Finalização: {doc.get('data_finalizacao')}")
        print(f"Duração (calc): {doc.get('duracao')}")
        
        msgs = doc.get('mensagens', [])
        print(f"Qtd Mensagens: {len(msgs)}")
        if msgs:
            print(f"Tipo 1ª Msg: {msgs[0].get('tipo') if isinstance(msgs[0], dict) else '?'}")
            
        log = doc.get('log_fases', [])
        print(f"Log Fases (Count): {len(log)}")
        for l in log:
            print(f" - {l.get('tipo')} at {l.get('date')}")
            
        print(f"Tempo Fila: {doc.get('tempo_fila')}")
        print(f"Canal: {doc.get('canal')}")
        print(f"Setor: {doc.get('setor')}")

if __name__ == "__main__":
    investigate_protocols()
