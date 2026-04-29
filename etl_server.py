# =====================================================
# etl_server.py — API REST para o Pipeline ETL
# Confeitaria Carambolo | Banco teiko
# =====================================================
# Servidor FastAPI que expõe endpoints para upload de
# arquivos e execução do pipeline ETL via HTTP.
# =====================================================

import os
import shutil
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

import config
from scripts.etl_pipeline import run_etl_api

# =====================================================
# CONFIGURAÇÃO DO SERVIDOR
# =====================================================

app = FastAPI(
    title="Carambolo ETL API",
    description="API para upload de arquivos e execução do pipeline ETL da Confeitaria Carambolo",
    version="1.0.0",
)

# CORS — permite requisições do app mobile
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger = config.setup_logging('etl_server')

# Tipos de arquivo aceitos
ALLOWED_EXTENSIONS = {'.csv', '.xlsx'}

# Nomes de arquivo esperados pelo ETL
EXPECTED_FILES = {
    'massas.csv', 'coberturas.csv', 'recheios_unitarios.csv',
    'produtos_fornada.csv', 'enderecos.csv',
    'usuarios.xlsx', 'pedidos_bolo.xlsx', 'pedidos_fornada.xlsx',
}


# =====================================================
# ENDPOINTS
# =====================================================

@app.get("/etl/status")
async def health_check():
    """Verifica se o servidor ETL está ativo."""
    return {
        "status": "online",
        "service": "Carambolo ETL API",
        "timestamp": datetime.now().isoformat(),
        "database": f"{config.MYSQL_DATABASE}@{config.MYSQL_HOST}:{config.MYSQL_PORT}",
        "data_path": str(config.DATA_RAW_PATH),
    }


@app.post("/etl/upload")
async def upload_and_run_etl(files: list[UploadFile] = File(...)):
    """
    Recebe arquivos CSV/XLSX, salva em data/raw/ e executa o pipeline ETL.

    Aceita múltiplos arquivos via multipart/form-data.
    Os arquivos devem ter os nomes esperados pelo ETL:
    massas.csv, coberturas.csv, recheios_unitarios.csv,
    produtos_fornada.csv, enderecos.csv, usuarios.xlsx,
    pedidos_bolo.xlsx, pedidos_fornada.xlsx
    """
    if not files:
        raise HTTPException(status_code=400, detail="Nenhum arquivo enviado.")

    raw_path = config.DATA_RAW_PATH
    raw_path.mkdir(parents=True, exist_ok=True)

    saved_files = []
    warnings = []

    # 1) Validar e salvar arquivos
    for file in files:
        filename = file.filename
        ext = Path(filename).suffix.lower()

        # Validar extensão
        if ext not in ALLOWED_EXTENSIONS:
            warnings.append(f"Arquivo ignorado (extensão inválida): {filename}")
            logger.warning(f"Extensão inválida: {filename}")
            continue

        # Avisar se o nome não é esperado (mas salvar mesmo assim)
        if filename.lower() not in {f.lower() for f in EXPECTED_FILES}:
            warnings.append(
                f"Arquivo '{filename}' não é um nome esperado pelo ETL. "
                f"Nomes esperados: {', '.join(sorted(EXPECTED_FILES))}"
            )

        # Salvar arquivo
        dest = raw_path / filename
        try:
            with open(dest, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            saved_files.append(filename)
            logger.info(f"Arquivo salvo: {dest} ({len(content)} bytes)")
        except Exception as e:
            logger.error(f"Erro ao salvar {filename}: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Erro ao salvar arquivo {filename}: {str(e)}"
            )

    if not saved_files:
        raise HTTPException(
            status_code=400,
            detail="Nenhum arquivo válido foi enviado. Extensões aceitas: .csv, .xlsx"
        )

    # 2) Executar ETL
    logger.info(f"Iniciando ETL com {len(saved_files)} arquivo(s)...")

    try:
        resultado = run_etl_api()
    except Exception as e:
        logger.error(f"Erro durante execução do ETL: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro durante execução do ETL: {str(e)}"
        )

    return JSONResponse(
        status_code=200,
        content={
            "status": "success",
            "message": f"ETL concluído com sucesso!",
            "arquivos_salvos": saved_files,
            "avisos": warnings,
            "etl_resultado": resultado,
        }
    )


@app.get("/etl/tables")
async def get_table_counts():
    """Retorna contagem de registros em cada tabela."""
    from scripts.etl_pipeline import ORDEM_CARGA

    try:
        engine = config.get_engine()
        counts = {}

        with engine.connect() as conn:
            for tabela in ORDEM_CARGA:
                try:
                    result = conn.execute(text(f'SELECT COUNT(*) FROM `{tabela}`'))
                    counts[tabela] = result.scalar()
                except Exception:
                    counts[tabela] = -1  # tabela não existe ou erro

        total = sum(v for v in counts.values() if v > 0)

        return {
            "status": "success",
            "tabelas": counts,
            "total_registros": total,
            "timestamp": datetime.now().isoformat(),
        }

    except Exception as e:
        logger.error(f"Erro ao consultar tabelas: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao consultar banco de dados: {str(e)}"
        )


@app.get("/etl/files")
async def list_raw_files():
    """Lista os arquivos atualmente em data/raw/."""
    raw_path = config.DATA_RAW_PATH

    if not raw_path.exists():
        return {"files": [], "message": "Diretório data/raw/ não encontrado."}

    files = []
    for f in raw_path.iterdir():
        if f.is_file() and f.suffix.lower() in ALLOWED_EXTENSIONS:
            files.append({
                "name": f.name,
                "size_bytes": f.stat().st_size,
                "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
            })

    return {
        "status": "success",
        "files": sorted(files, key=lambda x: x["name"]),
        "expected_files": sorted(EXPECTED_FILES),
        "total": len(files),
    }


# =====================================================
# INICIALIZAÇÃO
# =====================================================

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("ETL_API_PORT", "8001"))
    host = os.getenv("ETL_API_HOST", "0.0.0.0")

    logger.info(f"Iniciando ETL API em {host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info")
