# backend/app/api/clean.py
from fastapi import APIRouter
from app.schemas.clean import CleanRequest
from app.core.text_cleaner import limpar_texto_bruto
from app.core.llm_cleaner import limpar_texto_com_ia

router = APIRouter(prefix="/api/v1", tags=["limpeza"])

@router.post("/clean")
def clean(req: CleanRequest):
    entrada = req.texto
    
    # 1. Primeiro faz a limpeza local (Regex, espaços, etc) que já existia
    texto_limpo_local = limpar_texto_bruto(entrada)
    
    # 2. Depois joga para a DeepSeek limpar o lixo invisível e arrumar os parágrafos
    try:
        texto_final = limpar_texto_com_ia(texto_limpo_local)
    except Exception as e:
        print(f"[ERRO] Falha na IA, usando limpeza local: {e}")
        texto_final = texto_limpo_local

    # Logs para você acompanhar no terminal
    print(f"[CLEAN] ENTRADA: {repr(entrada[:100])}...")
    print(f"[CLEAN] SAIDA IA: {repr(texto_final[:100])}...")
    
    return {"texto_limpo": texto_final}