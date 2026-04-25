
from app.routers.dashboard import get_nao_atendidas_recuperadas
import asyncio
from datetime import datetime, timedelta

async def test_endpoint():
    end = datetime.now()
    start = end - timedelta(days=7)
    
    print(f"Testando endpoint híbrido de {start} a {end}...")
    try:
        result = await get_nao_atendidas_recuperadas(
            start.strftime("%Y-%m-%d %H:%M:%S"), 
            end.strftime("%Y-%m-%d %H:%M:%S")
        )
        
        na = result["nao_atendidas"]
        recup = result["recuperadas"]
        
        print(f"✅ Sucesso! Encontradas {len(na)} não atendidas e {len(recup)} recuperadas.")
        
        if na:
            print(f"Exemplo NA: {na[0]}")
        if recup:
            print(f"Exemplo Recuperada: {recup[0]}")
            
    except Exception as e:
        print(f"❌ Erro ao chamar endpoint: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_endpoint())
