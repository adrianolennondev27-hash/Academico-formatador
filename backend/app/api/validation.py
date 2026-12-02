from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import requests
import json
import os

from app.validators.spelling import verificar_ortografia
from app.validators.grammar import verificar_gramatica
from app.validators.structure import validar_estrutura

router = APIRouter(prefix="/api/v1", tags=["validação"])

# A chave é puxada das variáveis de ambiente do Render
API_KEY = os.getenv("DEEPSEEK_API_KEY")

class TextoRequest(BaseModel):
    texto: str

class EstruturaRequest(BaseModel):
    texto: str
    tipo_trabalho: str

class DeepSeekRequest(BaseModel):
    texto: str

class OrganizarRequest(BaseModel):
    texto: str
    prompt: str

class AlinhamentoRequest(BaseModel):
    texto: str
    alinhamento: str

class ReferenciasRequest(BaseModel):
    referencias: str

class AnaliseFinalRequest(BaseModel):
    texto: str

def chamar_deepseek(prompt: str, temperature: float = 0.3):
    if not API_KEY:
        raise HTTPException(status_code=500, detail="Chave da API não configurada no servidor.")
    
    try:
        res = requests.post(
            "https://api.deepseek.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
            json={"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}], "temperature": temperature},
            timeout=60
        )
        res.raise_for_status()
        return res.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro na IA: {str(e)}")

@router.post("/validar")
def validar_texto(req: TextoRequest):
    erros_ortografia = verificar_ortografia(req.texto)
    erros_gramatica = verificar_gramatica(req.texto)
    return {"status": "sucesso", "total_alertas": len(erros_ortografia) + len(erros_gramatica), "ortografia": erros_ortografia, "gramatica": erros_gramatica}

@router.post("/validar-estrutura")
def validar_estrutura_endpoint(req: EstruturaRequest):
    alertas = validar_estrutura(req.texto, req.tipo_trabalho.lower())
    return {"status": "sucesso", "tipo_trabalho": req.tipo_trabalho, "total_alertas": len(alertas), "alertas": alertas}

@router.post("/refinar-deepseek")
def refinar_deepseek(req: DeepSeekRequest):
    prompt = f"Leia o texto e sugira um título acadêmico formal (máx 10 palavras) e uma nota para folha de rosto.\nResponda APENAS JSON com 'titulo' e 'nota'.\nTexto: {req.texto[:2000]}"
    resposta = chamar_deepseek(prompt)
    try:
        texto_limpo = resposta.replace("```json", "").replace("```", "").strip()
        return json.loads(texto_limpo)
    except:
        return {"titulo": "Título do Trabalho", "nota": "Trabalho acadêmico."}

@router.post("/organizar-deepseek")
def organizar_deepseek(req: OrganizarRequest):
    prompt = f"Siga a ordem: '{req.prompt}'. CORRIJA erros de português. NÃO invente conteúdo. Retorne APENAS o texto final.\nTexto: {req.texto}"
    return {"texto_organizado": chamar_deepseek(prompt, 0.2)}

@router.post("/alinhamento-ia")
def alinhamento_ia(req: AlinhamentoRequest):
    prompt = f"Prepare o texto para alinhamento '{req.alinhamento}'. Remova quebras inúteis, mantenha parágrafos e corrija erros ortográficos.\nTexto: {req.texto}"
    return {"texto_pronto": chamar_deepseek(prompt, 0.1)}

@router.post("/validar-referencias-deepseek")
def validar_referencias_deepseek(req: ReferenciasRequest):
    prompt = f"Analise as referências ABNT abaixo. Retorne APENAS JSON com 'status' ('ok' ou 'erro'), 'mensagem' e 'referencias_corrigidas'.\nReferências: {req.referencias}"
    resposta = chamar_deepseek(prompt, 0.1)
    try:
        texto_limpo = resposta.replace("```json", "").replace("```", "").strip()
        return json.loads(texto_limpo)
    except:
        return {"status": "ok", "mensagem": "", "referencias_corrigidas": req.referencias}

@router.post("/analise-final-deepseek")
def analise_final_deepseek(req: AnaliseFinalRequest):
    prompt = f"Analise coesão e sintaxe. Aponte erros curtos e reescreva o texto corrigido. Responda JSON com 'analise' e 'texto_corrigido'.\nTexto: {req.texto[:4000]}"
    resposta = chamar_deepseek(prompt, 0.2)
    try:
        texto_limpo = resposta.replace("```json", "").replace("```", "").strip()
        return json.loads(texto_limpo)
    except:
        raise HTTPException(status_code=500, detail="Erro ao processar resposta da IA.")