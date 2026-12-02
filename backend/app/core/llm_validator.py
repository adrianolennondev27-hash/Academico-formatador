# backend/app/core/llm_validator.py
import os
import re
from openai import OpenAI

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "sk-11828fa53fa24d1a992947902ed45c")

client = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url="https://api.deepseek.com"
)

def validar_texto_com_ia(texto_bruto: str) -> str:
    if not texto_bruto.strip():
        return texto_bruto

    prompt_sistema = """
    Você é um revisor acadêmico sênior. Organize o texto a seguir.
    REGRAS:
    1. PRESERVE os símbolos jurídicos § (parágrafo) e º (ordinal).
    2. Corrija erros de português, mas NÃO mude o vocabulário jurídico.
    3. Separe perguntas e respostas usando DUAS QUEBRAS DE LINHA (Enter duas vezes).
    4. É PROIBIDO usar tags HTML. Retorne apenas texto puro.
    5. REGRA VITAL PARA AS REFERÊNCIAS: 
       - Separe CADA referência bibliográfica usando DUAS QUEBRAS DE LINHA. Se houver "BRASIL. Decreto...", "BRASIL. Lei...", cada um deve ser um parágrafo separado.
       - É OBRIGATÓRIO colocar DOIS ASTERISCOS (**) no título das obras. NUNCA esqueça. 
       - Exemplo exato: "GRECO, Rogério. **Curso de Direito Penal: Parte Geral**. Niterói: Impetus, 2017."
       - Exemplo de leis: "BRASIL. **Decreto-Lei nº 2.848, de 7 de dezembro de 1940**. Código Penal."
    """

    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": prompt_sistema},
                {"role": "user", "content": texto_bruto}
            ],
            temperature=0.1, 
            max_tokens=4000, 
        )
        texto_ia = response.choices[0].message.content.strip()
        
        texto_ia = re.sub(r'<[^>]+>', '', texto_ia) 
        texto_ia = texto_ia.replace('None', '') 
        
        texto_ia = re.sub(r'(Questão \d+)', r'\n\n\1', texto_ia)
        texto_ia = re.sub(r'(Resposta:)', r'\n\1', texto_ia)
        texto_ia = re.sub(r'(Exemplo:)', r'\n\1', texto_ia)
        
        return texto_ia.strip()
    except Exception as e:
        print(f"[ERRO VALIDADOR IA] {e}")
        return texto_bruto