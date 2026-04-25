import sys
import os
import asyncio
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import get_db
from app.routers.dashboard import get_nao_atendidas_recuperadas

async def verify_fix_async():
    print("--- Verificando Correção de Recuperação ---")
    
    start = "2026-02-11T00:00:00Z"
    end = "2026-02-11T23:59:59Z"
    
    try:
        # Await the coroutine
        data = await get_nao_atendidas_recuperadas(start, end)
        
        na_list = data["nao_atendidas"]
        target = "61995401902"
        found = False
        
        print(f"Total NAs: {len(na_list)}")
        
        for item in na_list:
            if item["numero"] == target:
                found = True
                print(f"Found Target: {target}")
                print(f"  Data: {item['data']}")
                print(f"  Recuperado Flag: {item.get('recuperado')}")
                print(f"  Data Recuperacao: {item.get('data_recuperacao')}")
                
        if not found:
            print(f"❌ Target {target} not found in NA list.")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(verify_fix_async())
