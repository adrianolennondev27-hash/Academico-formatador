# backend/app/abnt/formatter.py
from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from io import BytesIO
import re
import unicodedata

SEPARADORES_NOMES_RE = re.compile(
    r"[\u002C\u003B\u060C\u061B\u201A\u201B\u3001\uFF0C\uFF1B]+"
)

def _configurar_margens(secao):
    secao.top_margin = Cm(3)
    secao.left_margin = Cm(3)
    secao.bottom_margin = Cm(2)
    secao.right_margin = Cm(2)

def _limpar_footer(footer_obj):
    for p in list(footer_obj.paragraphs):
        p._element.getparent().remove(p._element)
    return footer_obj.add_paragraph()

def _escrever_cidade_ano(footer_obj, cidade: str, ano: str):
    p = _limpar_footer(footer_obj)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if cidade:
        run = p.add_run(cidade) # Removido o .title() para respeitar o que foi digitado
        run.font.name = 'Arial'
        run.font.size = Pt(12)
    if ano:
        p_ano = footer_obj.add_paragraph()
        p_ano.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p_ano.add_run(ano)
        run.font.name = 'Arial'
        run.font.size = Pt(12)

def _cidade_ano_no_footer(secao, cidade: str, ano: str):
    secao.footer.is_linked_to_previous = False
    secao.first_page_footer.is_linked_to_previous = False
    _escrever_cidade_ano(secao.footer, cidade, ano)
    _escrever_cidade_ano(secao.first_page_footer, cidade, ano)

def _limpar_footer_secao(secao):
    secao.footer.is_linked_to_previous = False
    secao.first_page_footer.is_linked_to_previous = False
    _limpar_footer(secao.footer)
    _limpar_footer(secao.first_page_footer)

def _adicionar_numeracao_paginas(secao, start_num=3):
    header = secao.header
    header.is_linked_to_previous = False
    p = header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = 'PAGE'
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    sectPr = secao._sectPr
    pgNumType = OxmlElement('w:pgNumType')
    pgNumType.set(qn('w:start'), str(start_num))
    sectPr.append(pgNumType)

def _separar_referencias(texto: str) -> list:
    if not texto.strip():
        return []
    texto = texto.replace("\t", " ")
    blocos = re.split(r"\n{2,}", texto)
    
    linhas = []
    for bloco in blocos:
        bloco = bloco.strip()
        if not bloco:
            continue
            
        bloco_unico = re.sub(r"\n", " ", bloco).strip()
        
        # O PULO DO GATO: Separa por ponto final seguido de Autor OU BRASIL.
        partes = re.split(r"(?<=\.)\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,},)|(?<=\.)\s+(?=BRASIL\.)", bloco_unico)
        
        if len(partes) > 1:
            linhas.extend([p.strip() for p in partes if p.strip()])
        else:
            linhas.append(bloco_unico)

    return linhas

def _adicionar_pagina_referencias(doc, referencias_texto: str):
    p = doc.add_paragraph()
    p.paragraph_format.page_break_before = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("REFERÊNCIAS")
    run.bold = True
    run.font.size = Pt(12)

    referencias = _separar_referencias(referencias_texto)
    for ref in referencias:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(12)
        p.paragraph_format.first_line_indent = Cm(0)
        
        partes = ref.split("**")
        for i, parte in enumerate(partes):
            if not parte:
                continue
            run = p.add_run(parte)
            if i % 2 == 1:
                run.bold = True

def _separar_nomes(alunos_raw: str) -> list:
    if not alunos_raw:
        return []
    alunos_raw = unicodedata.normalize("NFC", alunos_raw)
    alunos_raw = alunos_raw.strip()
    alunos_raw = re.sub(r"[\t\n\r]+", " ", alunos_raw)
    alunos_raw = re.sub(r"\s+", " ", alunos_raw).strip()
    if SEPARADORES_NOMES_RE.search(alunos_raw):
        partes = SEPARADORES_NOMES_RE.split(alunos_raw)
        return [p.strip() for p in partes if p.strip()]
    nomes = re.findall(
        r"[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]+"
        r"(?:\s+(?:da|de|do|das|dos|e)\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]+"
        r"|\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]+)*",
        alunos_raw,
    )
    nomes = [n.strip() for n in nomes if len(n.strip()) > 3]
    if len(nomes) >= 2:
        return nomes
    return [alunos_raw]

def _detectar_titulo(paragrafo: str) -> tuple:
    match = re.match(r"^(\d+(?:\.\d+)*)\.?\s+(.+)$", paragrafo.strip())
    if match:
        numero = match.group(1)
        titulo = match.group(2).strip()
        if titulo and len(titulo) < 120:
            return numero, titulo
    return None, None

def _criar_sumario(doc, titulos: list):
    p = doc.add_paragraph()
    p.paragraph_format.page_break_before = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("SUMÁRIO")
    run.bold = True
    run.font.size = Pt(12)

    doc.add_paragraph()

    for numero, titulo in titulos:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.5
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        nivel = numero.count(".")
        if nivel == 0:
            p.paragraph_format.left_indent = Cm(0)
        elif nivel == 1:
            p.paragraph_format.left_indent = Cm(0.75)
        else:
            p.paragraph_format.left_indent = Cm(1.5)
        texto_sumario = f"{numero} {titulo.upper()}"
        run = p.add_run(texto_sumario)
        run.font.size = Pt(12)
        if nivel == 0:
            run.bold = True

def gerar_documento_abnt(metadados: dict, texto: str) -> BytesIO:
    doc = Document()

    estilo = doc.styles['Normal']
    estilo.font.name = 'Arial'
    estilo.font.size = Pt(12)
    estilo.paragraph_format.line_spacing = 1.5
    estilo.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    estilo.paragraph_format.space_after = Pt(0)

    lista_alunos = _separar_nomes(metadados.get("aluno", ""))
    paragrafos = [p.strip() for p in texto.split('\n\n') if p.strip()]
    
    titulos_detectados = []
    for par in paragrafos:
        num, tit = _detectar_titulo(par)
        if num:
            titulos_detectados.append((num, tit))

    tem_folha_rosto = bool(metadados.get("incluir_folha_rosto") and metadados.get("natureza_trabalho"))
    tem_sumario = bool(metadados.get("incluir_sumario") and titulos_detectados)
    tem_referencias = bool(metadados.get("incluir_referencias") and metadados.get("referencias", "").strip())

    cidade = metadados.get("cidade", "") # Removido o .title()
    ano = metadados.get("ano", "")

    # CAPA
    secao_1 = doc.sections[0]
    _configurar_margens(secao_1)
    secao_1.different_first_page_header_footer = True
    _cidade_ano_no_footer(secao_1, cidade, ano)

    p = doc.add_paragraph(metadados.get("instituicao", "").upper())
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(metadados.get("curso", ""))
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    primeiro = True
    for nome in lista_alunos:
        p = doc.add_paragraph(nome)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if primeiro:
            p.paragraph_format.space_before = Pt(100)
            primeiro = False

    p = doc.add_paragraph(metadados.get("titulo", "").upper())
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].bold = True
    p.paragraph_format.space_before = Pt(140)

    # FOLHA DE ROSTO
    if tem_folha_rosto:
        secao_2 = doc.add_section(WD_SECTION.NEW_PAGE)
        _configurar_margens(secao_2)
        secao_2.different_first_page_header_footer = True
        _cidade_ano_no_footer(secao_2, cidade, ano)

        primeiro = True
        for nome in lista_alunos:
            p = doc.add_paragraph(nome)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if primeiro:
                p.paragraph_format.space_before = Pt(20)
                primeiro = False

        p = doc.add_paragraph(metadados.get("titulo", "").upper())
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.runs[0].bold = True
        p.paragraph_format.space_before = Pt(40)

        natureza_txt = metadados.get("natureza_trabalho", "")
        p = doc.add_paragraph(natureza_txt)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(8)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(30)

        professor = metadados.get("professor", "").strip()
        if professor and professor.lower() not in natureza_txt.lower():
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.left_indent = Cm(8)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(15)
            run = p.add_run(f"Professor(a): {professor}")
            run.font.name = 'Arial'
            run.font.size = Pt(12)

    # SUMÁRIO
    if tem_sumario:
        secao_sumario = doc.add_section(WD_SECTION.NEW_PAGE)
        _configurar_margens(secao_sumario)
        secao_sumario.different_first_page_header_footer = True
        _limpar_footer_secao(secao_sumario)
        _criar_sumario(doc, titulos_detectados)

    # TEXTO
    secao_texto = doc.add_section(WD_SECTION.NEW_PAGE)
    _configurar_margens(secao_texto)
    _limpar_footer_secao(secao_texto)
    _adicionar_numeracao_paginas(secao_texto, start_num=3)

    for par in paragrafos:
        num, tit = _detectar_titulo(par)
        if num:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(12)
            run = p.add_run(f"{num} {tit.upper()}")
            run.bold = True
        else:
            p = doc.add_paragraph(par)
            p.paragraph_format.first_line_indent = Cm(1.25)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_after = Pt(0)

    if tem_referencias:
        _adicionar_pagina_referencias(doc, metadados.get("referencias", ""))

    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer