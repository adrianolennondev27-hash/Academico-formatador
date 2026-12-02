const API_URL = process.env.NEXT_PUBLIC_API_URL || "https://seu-backend-no-render.onrender.com/api/v1";

export interface MetadadosABNT {
  instituicao: string;
  curso: string;
  titulo: string;
  aluno: string;
  professor: string;
  cidade: string;
  ano: string;
}

export async function validarTexto(texto: string) {
  const res = await fetch(`${API_URL}/validar`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ texto }),
  });
  if (!res.ok) throw new Error("Erro na validação");
  return res.json();
}

export async function organizarTexto(texto: string, prompt: string) {
  const res = await fetch(`${API_URL}/organizar-deepseek`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ texto, prompt }), // Sem api_key!
  });
  if (!res.ok) throw new Error("Erro ao organizar");
  return res.json();
}

export async function refinarTexto(texto: string) {
  const res = await fetch(`${API_URL}/refinar-deepseek`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ texto }),
  });
  if (!res.ok) throw new Error("Erro na IA");
  return res.json();
}

// Adicione as outras funções (analise-final, alinhamento, etc) removendo o api_key do body da mesma forma.