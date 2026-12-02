import re
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.schemas.abnt import MetadadosABNT
from app.abnt.formatter import gerar_documento_abnt, _separar_nomes
from app.abnt.pdf_converter import converter_docx_para_pdf
from app.core.llm_validator import validar_texto_com_ia
from app.core.deep_cleaner import faxina_unicode # <-- IMPORTANDO O NOVO ARQUIVO

router = APIRouter(prefix="/api/v1", tags=["abnt"])


def _nome_arquivo(titulo: str, ext: str) -> str:
    limpo = re.sub(r'[^\w\s-]', '', titulo).strip().replace(" ", "_")
    return f"{limpo or 'trabalho'}_ABNT.{ext}"


@router.post("/gerar-abnt")
def gerar_abnt(dados: MetadadosABNT):
    try:
        metadados = dados.model_dump()
        metadados["aluno"] = metadados.get("aluno", "").strip()
        texto = metadados.pop("texto_limpo")
        
        print("[ABNT] Iniciando validação contextual com IA...")
        texto_validado = validar_texto_com_ia(texto)
        
        # AQUI ENTRA A FAXINA FINAL (Remove os lixos que a IA deixou passar)
        print("[ABNT] Aplicando faxina profunda de caracteres invisíveis...")
        texto_final = faxina_unicode(texto_validado)
        
        buffer_docx = gerar_documento_abnt(metadados, texto_final)
        
        headers = {
            "Content-Disposition":
                f'attachment; filename="{_nome_arquivo(metadados["titulo"], "docx")}"'
        }
        return StreamingResponse(
            buffer_docx,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers=headers,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro: {str(e)}")


@router.post("/gerar-abnt-pdf")
def gerar_abnt_pdf(dados: MetadadosABNT):
    try:
        metadados = dados.model_dump()
        metadados["aluno"] = metadados.get("aluno", "").strip()
        texto = metadados.pop("texto_limpo")
        
        print("[ABNT-PDF] Iniciando validação contextual com IA...")
        texto_validado = validar_texto_com_ia(texto)
        
        # FAXINA FINAL NO PDF TAMBÉM
        print("[ABNT-PDF] Aplicando faxina profunda...")
        texto_final = faxina_unicode(texto_validado)
        
        buffer_docx = gerar_documento_abnt(metadados, texto_final)
        buffer_pdf = converter_docx_para_pdf(buffer_docx)
        
        headers = {
            "Content-Disposition":
                f'attachment; filename="{_nome_arquivo(metadados["titulo"], "pdf")}"'
        }
        return StreamingResponse(
            buffer_pdf, media_type="application/pdf", headers=headers
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar PDF: {str(e)}")