
import asyncio
from app.routers.dashboard import get_nao_atendidas_recuperadas
from app.database import get_db
import datetime

async def verify():
    # Testar com um setor conhecido e intervalo recente
    start = "2026-02-09 00:00:00"
    end = "2026-02-09 23:59:59"
    setor = "centro_solucao" # Tentar outro setor se vazio
    
    print(f"=== TESTE DE CORREÇÃO ===")
    print(f"Buscando dados para setor='{setor}' de {start} a {end}")
    
    try:
        data = await get_nao_atendidas_recuperadas(start, end, setor)
        
        na_list = data["nao_atendidas"]
        rec_list = data["recuperadas"]
        
        print(f"Total NA: {len(na_list)}")
        print(f"Total Recuperadas: {len(rec_list)}")
        
        if na_list:
            dt = na_list[0]["data"]
            print(f"NA[0] Data: {dt}")
            print(f"NA[0] Type: {type(dt)}")
            if hasattr(dt, 'tzinfo'):
                print(f"NA[0] TZ: {dt.tzinfo}")
                
        if rec_list:
            print("✅ RECUPERADAS OK!")
            dt_recup = rec_list[0]["data_recuperacao"]
            print(f"REC[0] Data: {dt_recup}")
            print(f"REC[0] TZ: {dt_recup.tzinfo}")
        else:
            print("⚠️ Nenhuma Recuperada neste intervalo/setor.")
            
    except Exception as e:
        print(f"Erro no teste: {e}")

if __name__ == "__main__":
    asyncio.run(verify())
