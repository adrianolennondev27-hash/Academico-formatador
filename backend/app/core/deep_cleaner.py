# backend/app/core/deep_cleaner.py
import unicodedata

def faxina_unicode(texto: str) -> str:
    """
    Remove QUALQUER caractere invisível, MAS preserva as quebras de linha (\n) e tabs.
    """
    if not texto:
        return ""
    
    texto_limpo = []
    for c in texto:
        # 1. PRESERVA AS QUEBRAS DE LINHA E ESPAÇOS
        if c in ('\n', '\r', '\t', ' '):
            texto_limpo.append(c)
            continue
            
        categoria = unicodedata.category(c)
        # 2. Mantém apenas Letras, Números, Pontuação, Símbolos e Acentos
        if categoria[0] in ('L', 'N', 'P', 'S', 'M'):
            texto_limpo.append(c)
            
    return "".join(texto_limpo)