"""
Validações da Etapa 5 (Seção 6 do prompt do módulo): regras bloqueantes (que
impedem a geração do memorial) e avisos (não bloqueantes, só informativos na
tela de prévia) sobre a combinação de soluções/documentos/normas escolhida
pelo usuário no assistente, mais o escaneamento pós-geração de trechos
suspeitos de uma solução excluída (Seção 6, último parágrafo).
"""
from docx.oxml.ns import qn

from .gerador import nivel_titulo, normalizar


def validar(memorial, solucoes: set, documentos: set, normas: list, infra: set) -> dict:
    """`memorial` é qualquer objeto com os atributos cliente/municipio/uf/
    numero_documento (um `MemorialSdai` ou um `SimpleNamespace` de teste).
    `infra` é o subconjunto de chaves `infra_*` selecionadas (topologia e
    classe) — reaproveita as mesmas chaves de `regras_titulo`."""
    bloqueantes = []
    if not (memorial.cliente or "").strip():
        bloqueantes.append("Informe o cliente.")
    if not (memorial.municipio or "").strip():
        bloqueantes.append("Informe o município.")
    if not (memorial.uf or "").strip():
        bloqueantes.append("Informe a UF.")
    if not (memorial.numero_documento or "").strip():
        bloqueantes.append("Informe o número do documento.")
    if not normas:
        bloqueantes.append("Selecione ao menos uma norma em DOCUMENTOS DE REFERÊNCIA.")

    avisos = []
    det_automatico = bool(solucoes & {
        "fumaca_pontual", "aspiracao", "linear_fumaca", "calor_pontual",
        "linear_calor", "chama", "combinados",
    })

    if "aspiracao" in solucoes and "isometrico_aspiracao" not in documentos:
        avisos.append(
            'A solução "Detector de fumaça por aspiração" foi selecionada, mas o documento '
            '"Isométrico do sistema de aspiração de ar" não está marcado — a ABNT NBR 17240 exige '
            "esse isométrico para o sistema de aspiração; marque o documento na Etapa 3."
        )
    if "isometrico_aspiracao" in documentos and "aspiracao" not in solucoes:
        avisos.append(
            'O documento "Isométrico do sistema de aspiração de ar" está marcado, mas a solução '
            '"Detector de fumaça por aspiração" não foi selecionada — o subcapítulo será removido '
            "do memorial por depender também da solução aspiração."
        )
    if not det_automatico and "acionadores" not in solucoes:
        avisos.append(
            "Nenhum detector automático de incêndio e nenhum acionador manual foram selecionados — "
            "confira se o projeto realmente não prevê nenhuma forma de detecção/acionamento."
        )
    if not (solucoes & {"aviso_sonoro", "aviso_visual"}):
        avisos.append(
            "Nenhum avisador de alarme (sonoro ou visual) foi selecionado — confira se o projeto "
            "realmente não prevê avisadores."
        )
    if "supressao" in solucoes and "interfaces" not in solucoes:
        avisos.append(
            'A solução "Sistemas automáticos de supressão de incêndio" foi selecionada sem '
            '"Interfaces com equipamentos e sistemas" — confirme se a supressão não precisa de '
            "nenhuma interface de entrada/saída com outros sistemas."
        )
    if (infra & {"infra_classe_x", "infra_classe_w"}) and "infra_topologia_anel" not in infra:
        avisos.append(
            "Classe X ou Classe W foi selecionada sem a topologia em anel (redundante) — confirme "
            "se o caminho de transmissão atende ao requisito de redundância dessas classes."
        )

    return {"bloqueantes": bloqueantes, "avisos": avisos}


def _palavras_chave_por_solucao(mapa: dict) -> dict[str, list[str]]:
    """Deriva a lista de palavras/frases a procurar para cada chave de
    solução a partir dos próprios títulos de capítulo/subcapítulo do mapa
    (nunca um termo inventado fora do que já está em `memorial_sdai_mapa.json`)."""
    palavras: dict[str, list[str]] = {}
    for regra in mapa.get("regras_titulo", []):
        palavras.setdefault(regra["solucao"], []).append(regra["titulo"])
    for regra in mapa.get("regras_documento", []):
        exige = regra.get("exige_tambem_solucao")
        if exige:
            palavras.setdefault(exige, []).append(regra["titulo"])
    return palavras


def _paragrafos_do_corpo(doc_gerado):
    """Pula capa e sumário (as 2 primeiras seções do modelo) — o sumário é
    um campo TOC com texto em cache, que continua citando o título de um
    capítulo já removido do corpo até o Word recalculá-lo ao abrir (ver
    `w:updateFields`); teria produzido uma "ocorrência suspeita" falsa para
    toda e qualquer remoção, sempre. Só o corpo (3ª seção) é varrido."""
    sectPr_vistos = 0
    coletando = False
    for p in doc_gerado.paragraphs:
        if coletando:
            yield p
        pPr = p._p.find(qn("w:pPr"))
        if pPr is not None and pPr.find(qn("w:sectPr")) is not None:
            sectPr_vistos += 1
            if sectPr_vistos >= 2:
                coletando = True


def escanear_ocorrencias_suspeitas(doc_gerado, solucoes_excluidas: set, mapa: dict) -> list[dict]:
    """Varre os parágrafos do CORPO do documento JÁ GERADO (depois da
    remoção, pulando capa/sumário — ver `_paragrafos_do_corpo`) e aponta
    qualquer trecho que ainda contenha uma palavra-chave de uma solução
    excluída — sobra manual para revisão (Seção 6, "validações pós-
    geração"). Nunca bloqueante: é só uma lista pra revisão humana."""
    palavras_por_chave = _palavras_chave_por_solucao(mapa)
    termos = []
    for chave in solucoes_excluidas:
        for titulo in palavras_por_chave.get(chave, []):
            termo = normalizar(titulo)
            if termo:
                termos.append((chave, termo, titulo))

    paragrafos = list(_paragrafos_do_corpo(doc_gerado))
    if not paragrafos:  # modelo sem as 2 quebras de seção esperadas — varre tudo, por segurança
        paragrafos = list(doc_gerado.paragraphs)

    ocorrencias = []
    titulo_atual = "(início do corpo)"
    for p in paragrafos:
        if nivel_titulo(p) is not None and p.text.strip():
            titulo_atual = p.text.strip()
            continue
        texto = p.text.strip()
        if not texto:
            continue
        texto_norm = normalizar(texto)
        for chave, termo, titulo_original in termos:
            if termo in texto_norm:
                ocorrencias.append({
                    "solucao_excluida": chave,
                    "termo": titulo_original,
                    "capitulo": titulo_atual,
                    "trecho": texto[:200],
                })
    return ocorrencias
