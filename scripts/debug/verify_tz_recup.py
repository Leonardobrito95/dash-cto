
import asyncio
from app.routers.dashboard import get_nao_atendidas_recuperadas
from app.database import get_db

async def verify():
    # Testar com um setor conhecido e intervalo recente
    start = "2026-02-09 00:00:00"
    end = "2026-02-09 23:59:59"
    setor = "centro_solucao"
    
    print(f"Buscando dados para setor='{setor}'...")
    data = await get_nao_atendidas_recuperadas(start, end, setor)
    
    na_list = data["nao_atendidas"]
    rec_list = data["recuperadas"]
    
    print(f"Total NA: {len(na_list)}")
    print(f"Total Recuperadas: {len(rec_list)}")
    
    if na_list:
        dt = na_list[0]["data"]
        print(f"Exemplo Data NA: {dt} (Type: {type(dt)})")
        if hasattr(dt, 'tzinfo'):
            print(f"Timezone Info: {dt.tzinfo}")
        else:
            print("Timezone: None (Naive)")
            
    if rec_list:
        print("✅ Recuperadas Encontradas!")
        dt_recup = rec_list[0]["data_recuperacao"]
        print(f"Exemplo Data Recup: {dt_recup}")
    else:
        print("⚠️ Nenhuma Recuperada Encontrada (Verificar se deveria haver)")

if __name__ == "__main__":
    asyncio.run(verify())
