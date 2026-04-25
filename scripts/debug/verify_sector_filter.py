
from app.routers.dashboard import get_nao_atendidas_recuperadas
import asyncio
from datetime import datetime, timedelta

async def test_sector_filter():
    end = datetime.now()
    start = end - timedelta(days=7)
    
    print(f"Testando Filtro de Setor: {start} a {end}")
    
    # 1. Sem Setor (Todos)
    res_all = await get_nao_atendidas_recuperadas(
        start.strftime("%Y-%m-%d %H:%M:%S"), 
        end.strftime("%Y-%m-%d %H:%M:%S"),
        None
    )
    count_all = len(res_all["nao_atendidas"])
    print(f"Total NA (Sem Filtro): {count_all}")
    
    # 2. Com Setor (Centro de Solução - Suporte/SAC)
    res_sector = await get_nao_atendidas_recuperadas(
        start.strftime("%Y-%m-%d %H:%M:%S"), 
        end.strftime("%Y-%m-%d %H:%M:%S"),
        "centro_solucao"
    )
    count_sector = len(res_sector["nao_atendidas"])
    print(f"Total NA (Centro de Solução): {count_sector}")
    
    if count_sector < count_all:
        print("✅ Filtro funcionando! Contagem reduzida.")
    else:
        print("⚠️ Filtro não alterou contagem (ou todos pertencem ao setor).")

    # Verificação de Tipo
    if res_all["nao_atendidas"]:
        sample_id = res_all["nao_atendidas"][0].get("id_atendimento")
        print(f"Tipo de id_atendimento: {type(sample_id)}")
        if sample_id is None or isinstance(sample_id, str):
             print("✅ Tipo de ID válido (str ou None)")
        else:
             print(f"❌ Tipo INVÁLIDO: {type(sample_id)}")

if __name__ == "__main__":
    asyncio.run(test_sector_filter())
