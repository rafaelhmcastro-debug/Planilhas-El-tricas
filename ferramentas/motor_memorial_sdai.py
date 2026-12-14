"""
Motor de remoção condicional para o Memorial Descritivo SDAI.

Duas camadas de edição sobre o modelo .docx, nessa ordem:

1. Correções estruturais do modelo (aplicadas UMA VEZ por `preparar_modelo.py`,
   nunca por projeto): renomear um título errado, apagar um bloco de capítulos
   redundante, consertar uma numeração que reinicia à toa, tornar explícitas
   referências cruzadas que hoje apontam pra um número solto (da norma-fonte,
   não deste documento), e inserir os marcadores `[[SE:chave]]`/`[[FIM:chave]]`
   que a camada 2 usa.

2. Geração por projeto (usada por `preparar_modelo.py` só para os testes de
   fumaça, e depois pelo gerador real do app): dado o modelo já preparado e o
   conjunto de soluções/documentos escolhidos, remove capítulos inteiros (por
   título, usando `modelos/memorial_sdai_mapa.json`) e trechos marcados (por
   `[[SE:]]`/`[[FIM:]]`), sem nunca remover uma quebra de seção.

Compartilhado entre `preparar_modelo.py` e o futuro gerador do app — por isso
mora em `ferramentas/`, fora da árvore do `desktop/app/`, até a próxima fase
decidir o módulo definitivo.
"""
import json
import re
import unicodedata
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

RAIZ = Path(__file__).resolve().parent.parent
MODELO_ORIGINAL = RAIZ / "modelos" / "memorial_descritivo_SDAI.docx"
MODELO_PREPARADO = RAIZ / "modelos" / "memorial_descritivo_SDAI_modelo.docx"
MAPA_JSON = RAIZ / "modelos" / "memorial_sdai_mapa.json"

_NOMES_NIVEL = {
    1: ("Heading 1", "Título 1", "Titulo 1"),
    2: ("Heading 2", "Título 2", "Titulo 2"),
    3: ("Heading 3", "Título 3", "Titulo 3"),
}
_NIVEL_POR_NOME = {nome: nivel for nivel, nomes in _NOMES_NIVEL.items() for nome in nomes}

MARCADOR_SE = re.compile(r"^\[\[SE:([^\]]+)\]\]$")
MARCADOR_FIM = re.compile(r"^\[\[FIM:([^\]]+)\]\]$")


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
# Edições em parágrafo existente (reaproveitadas pela correção estrutural E
# pela futura substituição de campos {{...}} na geração por projeto)
# ---------------------------------------------------------------------------

def inserir_apos_substring(paragrafo, substring_alvo: str, texto_a_inserir: str) -> str:
    """Insere `texto_a_inserir` logo depois da primeira ocorrência de
    `substring_alvo` no texto do parágrafo, mesmo que o Word tenha dividido o
    texto em vários *runs* (comum em parágrafos editados mais de uma vez).

    Estratégia: concatena o texto de todos os runs, acha a posição, monta o
    texto novo e grava tudo no PRIMEIRO run (preservando a formatação dele),
    esvaziando os demais — seguro para os parágrafos tratados aqui (texto
    corrido, sem negrito/itálico no meio da frase)."""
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
    `texto_novo`, mesmo dividida em vários *runs* — mesma estratégia de
    `inserir_apos_substring` (grava tudo no primeiro run do parágrafo,
    esvazia os demais), então também "normaliza" a formatação do trecho
    trocado para a do primeiro run (ex.: remove um destaque/highlight que só
    existia no trecho substituído) — usada tanto pela correção estrutural
    (placeholders fixos → `{{campo}}`) quanto pela substituição de campos na
    geração por projeto."""
    runs = paragrafo.runs
    if not runs:
        raise ValueError("Parágrafo sem runs — nada para editar.")
    completo = texto_runs(paragrafo)
    pos = completo.find(substring_alvo)
    if pos == -1:
        raise ValueError(f"Substring {substring_alvo!r} não encontrada em: {completo!r}")
    fim = pos + len(substring_alvo)
    novo = completo[:pos] + texto_novo + completo[fim:]
    runs[0].text = novo
    for r in runs[1:]:
        r.text = ""
    return novo


def paragrafo_contendo(doc, trecho: str):
    """Acha o único parágrafo cujo texto contém `trecho` — levanta erro se
    não achar nenhum ou achar mais de um (a chamada deve ser específica o
    bastante pra ser inequívoca)."""
    candidatos = [p for p in doc.paragraphs if trecho in p.text]
    if not candidatos:
        raise ValueError(f"Nenhum parágrafo contém {trecho!r}.")
    if len(candidatos) > 1:
        raise ValueError(f"{len(candidatos)} parágrafos contêm {trecho!r} — seja mais específico.")
    return candidatos[0]


def paragrafo_de_titulo(doc, titulo_esperado: str, nivel_esperado: int):
    """Acha um parágrafo de título por texto normalizado (ignora
    maiúsculas/acentos/espaços) + nível — usado tanto pela correção
    estrutural quanto pela remoção por título da geração por projeto."""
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
    dela, preservando-a. Devolve quantos elementos (parágrafos/tabelas) foram
    removidos."""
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
    """Atalho: acha o título e remove o capítulo inteiro (usado pela correção
    estrutural para apagar o bloco redundante de capítulos de fonte)."""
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
    """Insere `[[SE:chave]]` logo ANTES de `primeiro_paragrafo` e
    `[[FIM:chave]]` logo DEPOIS de `ultimo_paragrafo` (podem ser o mesmo
    parágrafo, pra um trecho de uma linha só).

    `python-docx` só expõe `insert_paragraph_before` (nunca "depois") — para
    o FIM, a solução é inserir antes do IRMÃO SEGUINTE de `ultimo_paragrafo`;
    só cai no caminho manual (`OxmlElement` + `addnext`) se não houver um
    parágrafo-irmão ali (ex.: logo antes de uma tabela, ou fim do corpo)."""
    marcador_se = primeiro_paragrafo.insert_paragraph_before(f"[[SE:{chave}]]", style="Normal")
    proximo_elem = ultimo_paragrafo._p.getnext()
    if proximo_elem is not None and proximo_elem.tag == qn("w:p"):
        proximo = Paragraph(proximo_elem, ultimo_paragrafo._parent)
        marcador_fim = proximo.insert_paragraph_before(f"[[FIM:{chave}]]", style="Normal")
    else:
        from docx.oxml import OxmlElement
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
    mantendo o conteúdo. Devolve quantos elementos foram removidos no
    total."""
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
    """Varredura de segurança: nenhum `[[SE:`/`[[FIM:` deve sobrar no texto
    final, qualquer que seja a seleção."""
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
    """Expande chaves derivadas (ex.: `det_automatico` = verdadeiro se
    qualquer detector automático concreto foi selecionado) e devolve o
    conjunto completo de chaves efetivamente "ligadas"."""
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

    for regra in mapa.get("regras_titulo", []):
        chave = regra["solucao"]
        p = paragrafo_de_titulo(doc, regra["titulo"], regra["nivel"])
        if p is None:
            relatorio.setdefault("titulos_nao_encontrados", []).append(regra["titulo"])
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
            relatorio.setdefault("titulos_nao_encontrados", []).append(regra["titulo"])
            continue
        if mantem:
            relatorio["mantidos"].append(regra["titulo"])
        else:
            remover_capitulo(p)
            relatorio["removidos"].append(regra["titulo"])

    aplicar_marcadores(doc, solucoes_efetivas)
    return relatorio
