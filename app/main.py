
import logging
import sys
import os

# Adds the parent directory of 'app' to sys.path so that 'from app...' works
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.config import STATIC_DIR
from app.settings import settings
from app.routers import dashboard

# Configuração de Logging
logging.basicConfig(
    level=logging.WARNING,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("dashboard")

# Inicialização da App
app = FastAPI(title="Dashboard Call Center API", version="2.0.0")

# Middleware CORS — origens lidas do .env via settings.allowed_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET"],        # apenas leitura; sem POST/DELETE no frontend
    allow_headers=["Content-Type", "Accept"],
)

# Rotas
app.include_router(dashboard.router, prefix="/api")

# Rotas de Saúde
@app.get("/health")
async def health_check():
    return {"status": "OK", "version": "2.0.0"}

# Root Route (Frontend)
from fastapi.responses import FileResponse
@app.get("/")
async def read_index():
    index_path = f"{STATIC_DIR}/index.html"
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"error": "Frontend not found", "path": index_path}

@app.get("/logo.png")
async def read_logo():
    logo_path = f"{STATIC_DIR}/logo.png"
    if os.path.exists(logo_path):
        return FileResponse(logo_path)
    return {"error": "Logo not found", "path": logo_path}

# SPA Routes - Serve index.html for frontend paths
@app.get("/ligacoes")
@app.get("/equipe")
@app.get("/tma-tme")
@app.get("/atendimentos")
async def read_spa_routes():
    return await read_index()

@app.get("/favicon.ico")
async def read_favicon():
    favicon_path = f"{STATIC_DIR}/favicon.ico"
    if os.path.exists(favicon_path):
        return FileResponse(favicon_path)
    return {"error": "Favicon not found", "path": favicon_path}

# Servir Arquivos Estáticos (Frontend)
css_dir = f"{STATIC_DIR}/css"
js_dir  = f"{STATIC_DIR}/js"

try:
    app.mount("/css", StaticFiles(directory=css_dir), name="css")
    app.mount("/js",  StaticFiles(directory=js_dir),  name="js")
except Exception as e:
    logger.warning(f"Static files directory not found: {e}. Running in API-only mode?")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8005)
