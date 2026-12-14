"""
Gerador do Memorial Descritivo SDAI — cópia de runtime de
`ferramentas/motor_memorial_sdai.py` (dev tool usada por
`ferramentas/preparar_modelo.py` para preparar o modelo e testar o motor),
adaptada para rodar dentro do app empacotado: os caminhos do modelo e do
mapa de regras vêm de `database.pasta_recursos_empacotados()`, nunca de
`__file__` direto (quebra no executável empacotado — ver nota em
`database.pasta_recursos_empacotados()`).

Duas camadas de edição sobre o modelo .docx, nessa ordem:

1. Correções estruturais do modelo (aplicadas UMA VEZ por `preparar_modelo.py`,
   nunca por projeto, no modelo-fonte em `modelos/`): renomear um título
   errado, apagar um bloco de capítulos redundante, consertar uma numeração
   que reinicia à toa, tornar explícitas referências cruzadas soltas, trocar
   placeholders fixos (ex.: "Fazenda Carboval") por `{{campo}}`, e inserir os
   marcadores `[[SE:chave]]`/`[[FIM:chave]]` que a camada 2 usa. O resultado
   é copiado para `templates/memorial_descritivo_SDAI_modelo.docx`, que é o
   que este módulo lê em tempo de execução.

2. Geração por projeto (o que este módulo faz de fato, chamado pelo router):
   dado o modelo preparado e as soluções/documentos/normas escolhidos pelo
   usuário no assistente, remove capítulos inteiros (por título, usando
   `memorial_sdai_mapa.json`) e trechos marcados (por `[[SE:]]`/`[[FIM:]]`),
   substitui os campos `{{campo}}` pelos dados do projeto e reconstrói o
   capítulo DOCUMENTOS DE REFERÊNCIA a partir da biblioteca de normas
   selecionada — sem nunca remover uma quebra de seção.
"""
import json
import re
import unicodedata

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

from .. import database

TEMPLATE_DIR = database.pasta_recursos_empacotados() / "app" / "memorial_sdai" / "templates"
TEMPLATE_PATH = TEMPLATE_DIR / "memorial_descritivo_SDAI_modelo.docx"
MAPA_JSON = TEMPLATE_DIR / "memorial_sdai_mapa.json"


def abrir_modelo():
    """Abre uma cópia em memória do modelo preparado — chamado uma vez por
    geração, nunca reaproveitado entre gerações (cada `Document` é mutado em
    lugar)."""
    return Document(str(TEMPLATE_PATH))

_NOMES_NIVEL = {
    1: ("Heading 1", "Título 1", "Titulo 1"),
    2: ("Heading 2", "Título 2", "Titulo 2"),
    3: ("Heading 3", "Título 3", "Titulo 3"),
}
_NIVEL_POR_NOME = {nome: nivel for nivel, nomes in _NOMES_NIVEL.items() for nome in nomes}

MARCADOR_SE = re.compile(r"^\[\[SE:([^\]]+)\]\]$")
MARCADOR_FIM = re.compile(r"^\[\[FIM:([^\]]+)\]\]$")

# UF -> nome correto do Corpo de Bombeiros Militar estadual (requisito: o
# texto de CRITÉRIOS DE PROJETO cita o CBM do estado do projeto, não sempre
# o de Minas Gerais como no modelo original).
CORPO_DE_BOMBEIROS_POR_UF = {
    "AC": "Corpo de Bombeiros Militar do Acre",
    "AL": "Corpo de Bombeiros Militar de Alagoas",
    "AP": "Corpo de Bombeiros Militar do Amapá",
    "AM": "Corpo de Bombeiros Militar do Amazonas",
    "BA": "Corpo de Bombeiros Militar da Bahia",
    "CE": "Corpo de Bombeiros Militar do Ceará",
    "DF": "Corpo de Bombeiros Militar do Distrito Federal",
    "ES": "Corpo de Bombeiros Militar do Espírito Santo",
    "GO": "Corpo de Bombeiros Militar de Goiás",
    "MA": "Corpo de Bombeiros Militar do Maranhão",
    "MT": "Corpo de Bombeiros Militar de Mato Grosso",
    "MS": "Corpo de Bombeiros Militar de Mato Grosso do Sul",
    "MG": "Corpo de Bombeiros Militar de Minas Gerais",
    "PA": "Corpo de Bombeiros Militar do Pará",
    "PB": "Corpo de Bombeiros Militar da Paraíba",
    "PR": "Corpo de Bombeiros Militar do Paraná",
    "PE": "Corpo de Bombeiros Militar de Pernambuco",
    "PI": "Corpo de Bombeiros Militar do Piauí",
    "RJ": "Corpo de Bombeiros Militar do Estado do Rio de Janeiro",
    "RN": "Corpo de Bombeiros Militar do Rio Grande do Norte",
    "RS": "Corpo de Bombeiros Militar do Rio Grande do Sul",
    "RO": "Corpo de Bombeiros Militar de Rondônia",
    "RR": "Corpo de Bombeiros Militar de Roraima",
    "SC": "Corpo de Bombeiros Militar de Santa Catarina",
    "SP": "Corpo de Bombeiros Militar do Estado de São Paulo",
    "SE": "Corpo de Bombeiros Militar de Sergipe",
    "TO": "Corpo de Bombeiros Militar do Tocantins",
}


# ---------------------------------------------------------------------------
# Utilidades de texto/título
# ---------------------------------------------------------------------------

def normalizar(texto: str) -> str:
    """Remove acentos, baixa pra minúsculo e colapsa espaços — pra comparar
    títulos sem depender de maiúsculas/acentuação/espaçamento exatos (o
    engenheiro pode reformatar o título no Word sem quebrar a busca)."""
    sem_acento = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", sem_acento).strip().lower()


def nivel_titulo(paragrafo) -> int | None:
    """1/2/3 se o parágrafo usa um estilo de título (Heading/Título N, em
    qualquer um dos nomes que o Word usa conforme o idioma do modelo), ou
    None se não for título."""
    return _NIVEL_POR_NOME.get(paragrafo.style.name)


def texto_runs(paragrafo) -> str:
    return "".join(r.text for r in paragrafo.runs)


# ---------------------------------------------------------------------------
# Edições em parágrafo existente
# ---------------------------------------------------------------------------

def inserir_apos_substring(paragrafo, substring_alvo: str, texto_a_inserir: str) -> str:
    """Insere `texto_a_inserir` logo depois da primeira ocorrência de
    `substring_alvo` no texto do parágrafo, mesmo que o Word tenha dividido o
    texto em vários *runs*. Grava tudo no primeiro run (preservando a
    formatação dele), esvaziando os demais."""
    runs = paragrafo.runs
    if not runs:
        raise ValueError("Parágrafo sem runs — nada para editar.")
    completo = texto_runs(paragrafo)
    pos = completo.find(substring_alvo)
    if pos == -1:
        raise ValueError(f"Substring {substring_alvo!r} não encontrada em: {completo!r}")
    fim = pos + len(substring_alvo)
    novo = completo[:fim] + texto_a_inserir + completo[fim:]
    runs[0].text = novo
    for r in runs[1:]:
        r.text = ""
    return novo


def substituir_trecho(paragrafo, substring_alvo: str, texto_novo: str) -> str:
    """Substitui a primeira ocorrência de `substring_alvo` pelo texto
    `texto_novo`, mesmo dividida em vários runs — mesma estratégia acima
    (grava tudo no primeiro run, esvazia os demais). Usado pela substituição
    de campos `{{campo}}` abaixo."""
    runs = paragrafo.runs
    if not runs:
        raise ValueError("Parágrafo sem runs — nada para editar.")
    completo = texto_runs(paragrafo)
    pos = completo.find(substring_alvo)
    if pos == -1:
        return completo
    fim = pos + len(substring_alvo)
    novo = completo[:pos] + texto_novo + completo[fim:]
    runs[0].text = novo
    for r in runs[1:]:
        r.text = ""
    return novo


def substituir_trecho_repetido(paragrafo, substring_alvo: str, texto_novo: str) -> int:
    """Como `substituir_trecho`, mas substitui TODAS as ocorrências no
    parágrafo (necessário para `{{campo}}` repetido mais de uma vez na mesma
    frase/tabela)."""
    vezes = 0
    while True:
        completo = texto_runs(paragrafo)
        if substring_alvo not in completo:
            return vezes
        substituir_trecho(paragrafo, substring_alvo, texto_novo)
        vezes += 1


def paragrafo_contendo(doc, trecho: str):
    """Acha o único parágrafo cujo texto contém `trecho` — levanta erro se
    não achar nenhum ou achar mais de um."""
    candidatos = [p for p in doc.paragraphs if trecho in p.text]
    if not candidatos:
        raise ValueError(f"Nenhum parágrafo contém {trecho!r}.")
    if len(candidatos) > 1:
        raise ValueError(f"{len(candidatos)} parágrafos contêm {trecho!r} — seja mais específico.")
    return candidatos[0]


def paragrafo_de_titulo(doc, titulo_esperado: str, nivel_esperado: int):
    """Acha um parágrafo de título por texto normalizado (ignora
    maiúsculas/acentos/espaços) + nível."""
    alvo = normalizar(titulo_esperado)
    for p in doc.paragraphs:
        if nivel_titulo(p) == nivel_esperado and normalizar(p.text) == alvo:
            return p
    return None


# ---------------------------------------------------------------------------
# Remoção de um capítulo/subcapítulo inteiro, por título
# ---------------------------------------------------------------------------

def remover_capitulo(paragrafo_titulo) -> int:
    """Remove o parágrafo-título e tudo que vem depois (parágrafos, tabelas,
    legendas, listas) até o próximo título de nível igual ou superior — nunca
    remove uma quebra de seção (`sectPr`); se a faixa tocar numa, para antes
    dela, preservando-a. Devolve quantos elementos foram removidos."""
    nivel = nivel_titulo(paragrafo_titulo)
    if nivel is None:
        raise ValueError("Parágrafo não é um título (Heading 1/2/3).")
    corpo = paragrafo_titulo._p.getparent()
    a_remover = [paragrafo_titulo._p]
    prox = paragrafo_titulo._p.getnext()
    while prox is not None:
        if prox.tag == qn("w:p"):
            pPr = prox.find(qn("w:pPr"))
            if pPr is not None and pPr.find(qn("w:sectPr")) is not None:
                break  # nunca remove a quebra de seção
            nivel_prox = nivel_titulo(Paragraph(prox, paragrafo_titulo._parent))
            if nivel_prox is not None and nivel_prox <= nivel:
                break
        a_remover.append(prox)
        prox = prox.getnext()
    for el in a_remover:
        corpo.remove(el)
    return len(a_remover)


def remover_intervalo_por_titulo(doc, titulo_inicial: str, nivel_inicial: int) -> int:
    p = paragrafo_de_titulo(doc, titulo_inicial, nivel_inicial)
    if p is None:
        raise ValueError(f"Título {titulo_inicial!r} (nível {nivel_inicial}) não encontrado.")
    return remover_capitulo(p)


# ---------------------------------------------------------------------------
# Marcadores [[SE:chave]] ... [[FIM:chave]]  (aceita "a|b" = OU)
# ---------------------------------------------------------------------------

def _chave_satisfeita(expressao: str, selecionadas: set) -> bool:
    return any(ch in selecionadas for ch in expressao.split("|"))


def inserir_marcadores_em_torno(primeiro_paragrafo, ultimo_paragrafo, chave: str):
    marcador_se = primeiro_paragrafo.insert_paragraph_before(f"[[SE:{chave}]]", style="Normal")
    proximo_elem = ultimo_paragrafo._p.getnext()
    if proximo_elem is not None and proximo_elem.tag == qn("w:p"):
        proximo = Paragraph(proximo_elem, ultimo_paragrafo._parent)
        marcador_fim = proximo.insert_paragraph_before(f"[[FIM:{chave}]]", style="Normal")
    else:
        novo = OxmlElement("w:p")
        ultimo_paragrafo._p.addnext(novo)
        marcador_fim = Paragraph(novo, ultimo_paragrafo._parent)
        marcador_fim.style = "Normal"
        marcador_fim.add_run(f"[[FIM:{chave}]]")
    return marcador_se, marcador_fim


def aplicar_marcadores(doc, selecionadas: set) -> int:
    """Processa todo `[[SE:]]`/`[[FIM:]]` do corpo do documento: remove o
    trecho inteiro (marcadores + conteúdo) quando a chave não está em
    `selecionadas`; quando está, remove só os dois parágrafos-marcadores,
    mantendo o conteúdo."""
    corpo = doc.element.body
    filhos = list(corpo)
    pilha = []
    a_remover = []
    for i, el in enumerate(filhos):
        if el.tag != qn("w:p"):
            continue
        texto = "".join(n.text or "" for n in el.iter(qn("w:t"))).strip()
        m_se = MARCADOR_SE.match(texto)
        if m_se:
            pilha.append((el, m_se.group(1), i))
            continue
        m_fim = MARCADOR_FIM.match(texto)
        if m_fim:
            if not pilha:
                raise ValueError(f"[[FIM:{m_fim.group(1)}]] sem [[SE:...]] correspondente.")
            el_se, chave_se, idx_se = pilha.pop()
            if chave_se != m_fim.group(1):
                raise ValueError(f"[[SE:{chave_se}]] fechado por [[FIM:{m_fim.group(1)}]] — não combinam.")
            if _chave_satisfeita(chave_se, selecionadas):
                a_remover.extend([el_se, el])
            else:
                a_remover.extend(filhos[idx_se:i + 1])
    if pilha:
        chaves_abertas = ", ".join(c for _, c, _ in pilha)
        raise ValueError(f"[[SE:...]] sem [[FIM:...]] correspondente: {chaves_abertas}")
    removidos = 0
    for el in a_remover:
        if el.getparent() is not None:
            corpo.remove(el)
            removidos += 1
    return removidos


def nenhum_marcador_sobrou(doc) -> bool:
    for p in doc.paragraphs:
        t = p.text
        if "[[SE:" in t or "[[FIM:" in t:
            return False
    return True


# ---------------------------------------------------------------------------
# Geração por projeto (usa o mapa.json)
# ---------------------------------------------------------------------------

def carregar_mapa(caminho=MAPA_JSON) -> dict:
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def resolver_derivadas(mapa: dict, selecionadas: set) -> set:
    efetivas = set(selecionadas)
    for chave, regra in mapa.get("derivadas", {}).items():
        if "qualquer_de" in regra and any(c in efetivas for c in regra["qualquer_de"]):
            efetivas.add(chave)
        if "todas_de" in regra and all(c in efetivas for c in regra["todas_de"]):
            efetivas.add(chave)
    return efetivas


def gerar_a_partir_da_selecao(doc, mapa: dict, solucoes: set, documentos: set) -> dict:
    """Aplica, sobre um `Document` já aberto do modelo PREPARADO, a remoção
    por título (capítulos de solução + subcapítulos de documentação) e os
    marcadores condicionais, conforme `solucoes`/`documentos` escolhidos.
    Devolve um pequeno relatório (capítulos removidos/mantidos) útil pra
    tela de prévia (Etapa 5)."""
    solucoes_efetivas = resolver_derivadas(mapa, solucoes)
    relatorio = {"removidos": [], "mantidos": []}

    # Pré-varredura (antes de remover qualquer coisa): registra se cada
    # título existe no modelo. Sem isso, um título nível 2/3 cujo capítulo
    # pai (nível 1) já foi removido antes dele nesta mesma lista apareceria
    # como falso "não encontrado" — na verdade só foi removido junto com o
    # pai, não é um problema de mapeamento.
    todas_as_regras = mapa.get("regras_titulo", []) + mapa.get("regras_documento", [])
    existe_inicialmente = {
        regra["titulo"]: paragrafo_de_titulo(doc, regra["titulo"], regra["nivel"]) is not None
        for regra in todas_as_regras
    }

    def _registrar_nao_encontrado(titulo):
        if existe_inicialmente[titulo]:
            relatorio["removidos"].append(titulo)  # já saiu junto com um capítulo-pai
        else:
            relatorio.setdefault("titulos_nao_encontrados", []).append(titulo)

    for regra in mapa.get("regras_titulo", []):
        chave = regra["solucao"]
        p = paragrafo_de_titulo(doc, regra["titulo"], regra["nivel"])
        if p is None:
            _registrar_nao_encontrado(regra["titulo"])
            continue
        if chave in solucoes_efetivas:
            relatorio["mantidos"].append(regra["titulo"])
        else:
            remover_capitulo(p)
            relatorio["removidos"].append(regra["titulo"])

    for regra in mapa.get("regras_documento", []):
        chave = regra["documento"]
        mantem = chave in documentos
        exige = regra.get("exige_tambem_solucao")
        if exige and exige not in solucoes_efetivas:
            mantem = False
        p = paragrafo_de_titulo(doc, regra["titulo"], regra["nivel"])
        if p is None:
            _registrar_nao_encontrado(regra["titulo"])
            continue
        if mantem:
            relatorio["mantidos"].append(regra["titulo"])
        else:
            remover_capitulo(p)
            relatorio["removidos"].append(regra["titulo"])

    aplicar_marcadores(doc, solucoes_efetivas)
    return relatorio


# ---------------------------------------------------------------------------
# Substituição de campos {{campo}} — corpo, tabelas (recursivo), cabeçalho e
# rodapé de toda seção.
# ---------------------------------------------------------------------------

def _substituir_campos_em_paragrafos(paragrafos, campos: dict) -> None:
    for p in paragrafos:
        if not p.runs:
            continue
        for chave, valor in campos.items():
            substituir_trecho_repetido(p, "{{" + chave + "}}", valor or "")


def _substituir_campos_em_tabela(tabela, campos: dict) -> None:
    for linha in tabela.rows:
        for celula in linha.cells:
            _substituir_campos_em_paragrafos(celula.paragraphs, campos)
            for sub_tabela in celula.tables:  # tabela aninhada dentro de célula
                _substituir_campos_em_tabela(sub_tabela, campos)


def substituir_campos(doc, campos: dict) -> None:
    """Substitui todo `{{chave}}` (ex.: `{{cliente}}`, `{{municipio}}`) pelo
    valor correspondente em `campos`, em qualquer lugar do documento: corpo,
    tabelas (inclusive aninhadas), e cabeçalho/rodapé de toda seção (e as
    tabelas que existirem dentro deles) — funciona mesmo com o texto do
    campo dividido em vários runs pelo Word."""
    _substituir_campos_em_paragrafos(doc.paragraphs, campos)
    for tabela in doc.tables:
        _substituir_campos_em_tabela(tabela, campos)
    for secao in doc.sections:
        for parte in (secao.header, secao.footer, secao.first_page_header, secao.first_page_footer,
                      secao.even_page_header, secao.even_page_footer):
            if parte is None:
                continue
            _substituir_campos_em_paragrafos(parte.paragraphs, campos)
            for tabela in parte.tables:
                _substituir_campos_em_tabela(tabela, campos)


def campos_do_memorial(memorial, corpo_bombeiros: str | None = None) -> dict:
    """Monta o dict de `{{campo}}` -> valor a partir de um registro
    `MemorialSdai` (ou qualquer objeto com os mesmos atributos) — separado
    de `substituir_campos` pra poder ser testado sem precisar de um
    documento aberto."""
    uf = (memorial.uf or "").strip().upper()
    return {
        "cliente": memorial.cliente or "",
        "municipio": memorial.municipio or "",
        "uf": uf,
        "empreendimento": memorial.empreendimento or "",
        "numero_documento": memorial.numero_documento or "",
        "revisao": memorial.revisao or "",
        "data": memorial.data.strftime("%d/%m/%Y") if getattr(memorial, "data", None) else "",
        "corpo_bombeiros": corpo_bombeiros or CORPO_DE_BOMBEIROS_POR_UF.get(uf, "Corpo de Bombeiros Militar"),
        "responsavel_tecnico": memorial.responsavel_tecnico or "",
        "crea": memorial.crea or "",
    }


# ---------------------------------------------------------------------------
# Reconstrução de DOCUMENTOS DE REFERÊNCIA a partir das normas selecionadas
# ---------------------------------------------------------------------------

_ESTILO_GRUPO = "Marcadores 1 Manabi"   # nome do órgão (ex.: "ABNT NBR - Normas Brasileiras")
_ESTILO_NORMA = "Marcadores 2 Manabi"   # "código:ano - título" dentro de um grupo
_ESTILO_ORGAO_SOLTO = "Marcadores 1 Manabi"  # órgão sem norma própria listada (ex.: "AISI ...;")


def _texto_norma(norma: dict) -> str:
    codigo = (norma.get("codigo") or "").strip()
    ano = (norma.get("ano") or "").strip()
    titulo = (norma.get("titulo") or "").strip()
    cab = codigo
    if ano:
        cab = f"{cab}:{ano}" if cab else ano
    if titulo:
        return f"{cab} - {titulo}" if cab else titulo
    return cab


def inserir_documentos_extras(doc, extras: list[dict]) -> None:
    """Insere, ao final do capítulo "DOCUMENTAÇÃO DE PROJETO" (depois do
    último subcapítulo que sobrou da remoção, antes do próximo capítulo),
    um novo subcapítulo (Heading 3) por documento extra de `extras` (dicts
    com `titulo`/`descricao`, Etapa 3) — a numeração vem do estilo "Heading 3"
    (ligado a uma lista multinível no modelo), nunca digitada aqui."""
    if not extras:
        return
    titulo_cap = paragrafo_de_titulo(doc, "DOCUMENTAÇÃO DE PROJETO", 1)
    if titulo_cap is None:
        raise ValueError('Capítulo "DOCUMENTAÇÃO DE PROJETO" não encontrado.')

    ancora_el = titulo_cap._p
    prox = titulo_cap._p.getnext()
    while prox is not None:
        if prox.tag == qn("w:p"):
            pPr = prox.find(qn("w:pPr"))
            if pPr is not None and pPr.find(qn("w:sectPr")) is not None:
                break
            nivel_prox = nivel_titulo(Paragraph(prox, titulo_cap._parent))
            if nivel_prox is not None and nivel_prox <= 1:
                break
        ancora_el = prox
        prox = prox.getnext()

    ancora = Paragraph(ancora_el, titulo_cap._parent)
    for extra in extras:
        novo_titulo_el = OxmlElement("w:p")
        ancora._p.addnext(novo_titulo_el)
        p_titulo = Paragraph(novo_titulo_el, ancora._parent)
        p_titulo.style = "Heading 3"
        p_titulo.add_run((extra.get("titulo") or "").strip())
        ancora = p_titulo

        descricao = (extra.get("descricao") or "").strip()
        if descricao:
            novo_corpo_el = OxmlElement("w:p")
            ancora._p.addnext(novo_corpo_el)
            p_corpo = Paragraph(novo_corpo_el, ancora._parent)
            p_corpo.style = "Normal"
            p_corpo.add_run(descricao)
            ancora = p_corpo


def substituir_documentos_referencia(doc, normas: list[dict]) -> None:
    """Apaga o conteúdo atual do capítulo "DOCUMENTOS DE REFERÊNCIA" (menos
    os 3 parágrafos finais, que são preservados) e reconstrói a lista de
    órgãos/normas a partir de `normas` (lista de dicts com `orgao`, `codigo`,
    `ano`, `titulo` — os 3 últimos `None` para um órgão sem norma própria),
    agrupados por `orgao` NA ORDEM em que aparecem em `normas` (a ordem
    escolhida pelo usuário no assistente)."""
    titulo_cap = paragrafo_de_titulo(doc, "DOCUMENTOS DE REFERÊNCIA", 1)
    if titulo_cap is None:
        raise ValueError('Capítulo "DOCUMENTOS DE REFERÊNCIA" não encontrado.')

    # Separa os 3 parágrafos finais (fixos) do resto do conteúdo a apagar.
    fixos_texto = [
        "Além das normas e regulamentos das organizações acima relacionadas, o projeto deve estar de acordo com todos os requisitos legais e regulamentos das autoridades locais. ",
        "Em caso de conflito, os critérios estabelecidos neste documento prevalecem sobre todos os demais documentos e normas. ",
        "O fornecimento completo, incluindo materiais, projeto, componentes, fabricação, montagem, ensaios, condições de serviço, desempenho e segurança pessoal e operacional, deve estar de acordo com os Órgãos Normativos e /ou Normas e Regulamentações indicadas.",
    ]

    corpo = titulo_cap._p.getparent()
    elementos_do_capitulo = []
    prox = titulo_cap._p.getnext()
    while prox is not None:
        if prox.tag == qn("w:p"):
            pPr = prox.find(qn("w:pPr"))
            if pPr is not None and pPr.find(qn("w:sectPr")) is not None:
                break
            nivel_prox = nivel_titulo(Paragraph(prox, titulo_cap._parent))
            if nivel_prox is not None and nivel_prox <= 1:
                break
        elementos_do_capitulo.append(prox)
        prox = prox.getnext()

    # Localiza, dentre os elementos do capítulo, os 3 parágrafos fixos finais
    # (sempre os últimos 3 parágrafos de texto "Normal" do capítulo).
    paragrafos_fixos_el = []
    for el in reversed(elementos_do_capitulo):
        if el.tag == qn("w:p"):
            texto = "".join(n.text or "" for n in el.iter(qn("w:t")))
            if texto.strip() in [t.strip() for t in fixos_texto]:
                paragrafos_fixos_el.append(el)
        if len(paragrafos_fixos_el) == 3:
            break
    paragrafos_fixos_el.reverse()

    # Remove tudo do capítulo MENOS o título e os 3 fixos (vamos reinserir os
    # fixos depois, na ordem certa, para não depender de preservar a posição
    # original deles em meio ao conteúdo removido).
    for el in elementos_do_capitulo:
        if el not in paragrafos_fixos_el:
            corpo.remove(el)
    for el in paragrafos_fixos_el:
        corpo.remove(el)

    # Ponto de ancoragem: insere tudo logo após o título do capítulo, sempre
    # um parágrafo novo por vez logo depois do último inserido (mantém a
    # ordem sem depender de `insert_paragraph_before`, que insere ANTES de
    # uma referência — aqui construímos pra frente, então precisamos inserir
    # DEPOIS da âncora a cada passo).
    ancora = titulo_cap

    def nova_apos(texto, estilo):
        nonlocal ancora
        novo_el = OxmlElement("w:p")
        ancora._p.addnext(novo_el)
        p = Paragraph(novo_el, ancora._parent)
        p.style = estilo
        p.add_run(texto)
        ancora = p
        return p

    nova_apos("Como referência os seguintes órgãos normativos.", "Normal")

    grupos: dict[str, list[dict]] = {}
    ordem_grupos: list[str] = []
    for norma in normas:
        orgao = norma["orgao"]
        if orgao not in grupos:
            grupos[orgao] = []
            ordem_grupos.append(orgao)
        grupos[orgao].append(norma)

    for orgao in ordem_grupos:
        itens = grupos[orgao]
        normas_do_grupo = [n for n in itens if _texto_norma(n)]
        if not normas_do_grupo:
            # Órgão sem norma própria listada: uma linha só com o nome.
            nova_apos(f"{orgao};", _ESTILO_ORGAO_SOLTO)
            continue
        nova_apos(f"{orgao} ", _ESTILO_GRUPO)
        for norma in normas_do_grupo:
            nova_apos(_texto_norma(norma), _ESTILO_NORMA)

    for texto in fixos_texto:
        nova_apos(texto, "Normal")
