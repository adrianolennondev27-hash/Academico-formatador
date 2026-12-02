# backend/app/core/llm_cleaner.py
from openai import OpenAI

# CHAVE DIRETO NO CÓDIGO (Apenas para teste)
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

client = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url="https://api.deepseek.com"
)

def limpar_texto_com_ia(texto_bruto: str) -> str:
    if not texto_bruto.strip():
        return texto_bruto

    prompt_sistema = """
    Você é um assistente de formatação de texto ABNT estritamente técnico e obedece a regras à risca.
    Sua única função é limpar o texto que o usuário enviar, sem alterar o conteúdo jurídico.
    
    Regras OBRIGATÓRIAS:
    1. Remova todos os caracteres de lixo invisíveis e corrompidos (exemplos:      , ou símbolos estranhos).
    2. Corrija quebras de parágrafos: se uma nova pergunta, título ou lista numerada (ex: 1), 2), 3)) estiver grudada no final de um parágrafo anterior, separe-a com uma quebra de linha (Enter).
    3. Remova numerações duplicadas ou perdidas no meio do texto (ex: se aparecer um "2)." solto no meio de uma frase, apague esse "2).").
    4. NÃO ALTERE NENHUMA PALAVRA do conteúdo original. NÃO corrija a gramática do autor. NÃO adicione informações. NÃO mude o sentido das frases.
    5. Formate o texto em parágrafos bem definidos.
    
    Retorne APENAS o texto limpo, sem explicações, sem tags markdown, sem comentários.
    """

    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": prompt_sistema},
                {"role": "user", "content": texto_bruto}
            ],
            temperature=0.1, 
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"[ERRO DEEPSEEK] {e}")
        return texto_bruto