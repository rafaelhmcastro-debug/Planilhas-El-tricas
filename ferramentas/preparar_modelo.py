"""
Prepara o modelo do Memorial Descritivo SDAI: lê `modelos/memorial_descritivo_SDAI.docx`
(nunca alterado por este script) e grava uma cópia em
`modelos/memorial_descritivo_SDAI_modelo.docx`, pronta pra revisão no Word,
com:

  1. O título errado do capítulo 14 corrigido ("DETECTORES DE INCÊNDIO POR
     VÍDEO (DIV)" → "DETECTOR DE CHAMA" — o corpo inteiro já era sobre
     detector de chama; só o título estava errado).
  2. O bloco redundante de capítulos de fonte de alimentação (que exigia só
     "conforme o fabricante") removido, mantendo a versão do capítulo 7
     (Equipamento de controle e indicação), que exige conformidade com a
     ABNT NBR 17240 — decisão do engenheiro: manter o que é exigido pelas
     normas.
  3. 18 referências cruzadas numéricas soltas (ex.: "item 10.6", "31.6") que
     não apontam pra nenhum capítulo deste documento — são números de
     cláusula da própria ABNT NBR 17240, carregados do texto-fonte sem
     adaptação — tornadas explícitas com "(ABNT NBR 17240)" ao lado.
  4. A numeração de "Zonas de detecção" parava de ser contínua (reiniciava em
     1) por um `numPr` solto no parágrafo; removido.
  5. O parágrafo de abertura de "Documentação de projeto" estava estilizado
     como título (Heading 2) por engano; voltou a ser texto normal.
  6. `w:updateFields` ligado, pra o Word recalcular sumário e campos ao abrir.
  7. Os marcadores `[[SE:chave]]`/`[[FIM:chave]]` inseridos em todo trecho que
     o `modelos/memorial_sdai_mapa.json` não consegue remover só por título
     (frases soltas em meio a capítulos que sempre ficam).
  12. "Fazenda Carboval em Paraoapebas/MG" (placeholder de exemplo do autor
      original, destacado em amarelo) vira "{{cliente}} em
      {{municipio}}/{{uf}}" — preenchido na geração por projeto.
  13. "Corpo de Bombeiros Militar de Minas Gerais" vira "{{corpo_bombeiros}}"
      — preenchido conforme a UF do projeto na geração.

Rodar com: `/caminho/do/venv/python3 ferramentas/preparar_modelo.py`
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx import Document  # noqa: E402

import motor_memorial_sdai as motor  # noqa: E402

REFERENCIAS_CRUZADAS = [
    # (trecho a localizar no parágrafo, trecho logo após o qual inserir "(ABNT NBR 17240)")
    ("item 10.6", "10.6"),
    ("item 10.8", "10.8"),
    ("de acordo com item 14.3.", "14.3"),
    ("de acordo com 14.3 e aos seguintes", "14.3"),
    ("de acordo com item 11.", "11"),
    ("além do estabelecido em 8.1.1,", "8.1.1"),
    ("de acordo com 8.1.1", "8.1.1"),
    ("de acordo com 8.1.2 e/ou", "8.1.2"),
    ("a uma zona de operação de acordo com 8.1.3.", "8.1.3"),
    ("(ver 8.1.1);", "8.1.1"),
    ("(ver 8.1.2);", "8.1.2"),
    ("de acordo com 31.5", "31.5"),
    ("de acordo com 31.4.", "31.4"),
    ("item 31.3;", "31.3"),
    ("inspeções e testes dos componentes do sistema de acordo com 31.6.", "31.6"),
    ("de acordo com 31.7 para", "31.7"),
    ("registradas na documentação de manutenção de acordo com 31.6.", "31.6"),
    ("inspeções e testes da instalação realizados de acordo com 31.6;", "31.6"),
    # Achado na revisão: mesmo padrão (cláusula da NBR 17240 sem adaptação),
    # dentro do subcapítulo "Aplicação em sistemas de tratamento de ar".
    ("etiquetados (ver 10.2).", "10.2"),
]


def corrigir_titulo_capitulo_14(doc) -> None:
    p = motor.paragrafo_contendo(doc, "DETECTORES DE INCÊNDIO POR VÍDEO (DIV)")
    if motor.nivel_titulo(p) != 1:
        raise ValueError("Capítulo 14 não é Heading 1 — modelo mudou, confira.")
    p.runs[0].text = "DETECTOR DE CHAMA"
    print('  [1] título do capítulo 14 corrigido para "DETECTOR DE CHAMA".')


def remover_capitulos_fonte_redundantes(doc) -> None:
    # 4 capítulos Heading-1 IRMÃOS (não aninhados um no outro) — cada um
    # precisa da sua própria chamada, senão `remover_capitulo` para no
    # primeiro Heading-1 seguinte (o próximo capítulo deste mesmo bloco).
    titulos = [
        "Fonte de alimentação auxiliar",
        "Fonte de energia principal",
        "Fonte de energia reserva",
        "Fonte de alimentação",
    ]
    total = 0
    for titulo in titulos:
        total += motor.remover_intervalo_por_titulo(doc, titulo, 1)
    print(f"  [2] bloco de 4 capítulos de fonte removido ({total} elementos) — mantida a versão do capítulo 7.")


def tornar_referencias_explicitas(doc) -> None:
    feitas = 0
    for trecho_paragrafo, numero in REFERENCIAS_CRUZADAS:
        p = motor.paragrafo_contendo(doc, trecho_paragrafo)
        antes = motor.texto_runs(p)
        motor.inserir_apos_substring(p, numero, " (ABNT NBR 17240)")
        depois = motor.texto_runs(p)
        print(f"  [3.{feitas + 1}] {antes!r}\n         -> {depois!r}")
        feitas += 1
    print(f"  [3] {feitas} referências cruzadas tornadas explícitas.")


def corrigir_numeracao_zonas_deteccao(doc) -> None:
    from docx.oxml.ns import qn
    p = motor.paragrafo_de_titulo(doc, "Zonas de detecção", 3)
    if p is None:
        raise ValueError('Título "Zonas de detecção" (nível 3) não encontrado.')
    pPr = p._p.find(qn("w:pPr"))
    numPr = pPr.find(qn("w:numPr")) if pPr is not None else None
    if numPr is None:
        print('  [4] "Zonas de detecção" já não tem numPr próprio — nada a fazer.')
        return
    pPr.remove(numPr)
    print('  [4] numPr que reiniciava a numeração em "Zonas de detecção" removido.')


def corrigir_estilo_intro_documentacao(doc) -> None:
    p = motor.paragrafo_contendo(doc, "A documentação de projeto deve conter no mínimo os seguintes entregáveis:")
    if motor.nivel_titulo(p) != 2:
        print(f"  [5] parágrafo já não está como título (estilo atual: {p.style.name!r}) — nada a fazer.")
        return
    p.style = doc.styles["Normal"]
    print('  [5] parágrafo de abertura de "Documentação de projeto" voltou a ser texto normal (era Heading 2).')


def ligar_atualizacao_de_campos(doc) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is not None:
        print("  [6] w:updateFields já estava ligado.")
        return
    el = OxmlElement("w:updateFields")
    el.set(qn("w:val"), "true")
    settings.insert(0, el)
    print("  [6] w:updateFields ligado — Word recalcula sumário e campos ao abrir.")


def templatizar_cliente_empreendimento(doc) -> None:
    """O trecho "Fazenda Carboval em Paraoapebas/MG" (destacado em amarelo no
    modelo, como um placeholder de exemplo do autor original) vira
    "{{cliente}} em {{municipio}}/{{uf}}" — a substituição genérica de
    campos (na geração por projeto) troca isso pelos dados reais do
    projeto, e o destaque amarelo some junto (o texto novo herda a
    formatação do primeiro run do parágrafo, que não é destacado)."""
    p = motor.paragrafo_contendo(doc, "Fazenda Carboval em Paraoapebas/MG")
    antes = motor.texto_runs(p)
    motor.substituir_trecho(p, "Fazenda Carboval em Paraoapebas/MG", "{{cliente}} em {{municipio}}/{{uf}}")
    print(f"  [12] {antes!r}\n         -> {motor.texto_runs(p)!r}")


def templatizar_corpo_bombeiros(doc) -> None:
    """"Corpo de Bombeiros Militar de Minas Gerais" (em CRITÉRIOS DE PROJETO)
    vira "{{corpo_bombeiros}}" — a geração por projeto preenche com o nome
    correto a partir da UF escolhida (ver CORPO_DE_BOMBEIROS_POR_UF em
    desktop/app/memorial_sdai/gerador.py)."""
    p = motor.paragrafo_contendo(doc, "Corpo de Bombeiros Militar de Minas Gerais")
    antes = motor.texto_runs(p)
    motor.substituir_trecho(p, "Corpo de Bombeiros Militar de Minas Gerais", "{{corpo_bombeiros}}")
    print(f"  [13] {antes!r}\n         -> {motor.texto_runs(p)!r}")


def _mover_para_depois(paragrafo, referencia):
    """Reposiciona `paragrafo` para logo depois de `referencia` na árvore —
    usado porque só existe `insert_paragraph_before`, nunca "depois"."""
    referencia._p.addnext(paragrafo._p)


def dividir_paragrafo_teto_alto(doc) -> None:
    """Troca o parágrafo único sobre tetos altos (>8 m) por 4 parágrafos
    (frase-base sempre presente + ponte condicional + um bullet por
    tecnologia), cada bullet com seu próprio marcador — fica gramaticalmente
    correto em qualquer combinação de aspiracao/linear_fumaca marcadas."""
    original = motor.paragrafo_contendo(
        doc, "Em recintos onde a altura do teto ou telhado é superior a 8 m do piso",
    )
    estilo_lista = doc.paragraphs[153].style  # mesmo estilo da lista de "zonas de detecção separadas"
    estilo_normal = doc.styles["Normal"]
    ancora = original

    def nova_apos(texto, estilo):
        nonlocal ancora
        p = ancora.insert_paragraph_before(texto, style=estilo)
        _mover_para_depois(p, ancora)
        ancora = p
        return p

    nova_apos(
        "Em recintos onde a altura do teto ou telhado é superior a 8 m do piso, o tipo e a "
        "localização do detector devem exigir considerações adicionais de engenharia referentes "
        "ao plume de fumaça.", estilo_normal,
    )
    nova_apos("[[SE:aspiracao|linear_fumaca]]", estilo_normal)
    nova_apos(
        "Neste caso, devem ser utilizados outros tipos de detectores, observando o ajuste de "
        "sensibilidade apropriado ao recinto que está sendo protegido, por exemplo:", estilo_normal,
    )
    nova_apos("[[SE:aspiracao]]", estilo_normal)
    nova_apos("Detectores de fumaça por aspiração (ver ABNT NBR ISO 7240-20);", estilo_lista)
    nova_apos("[[FIM:aspiracao]]", estilo_normal)
    nova_apos("[[SE:linear_fumaca]]", estilo_normal)
    nova_apos("Detectores de fumaça do tipo linear utilizando um feixe óptico transmitido (ver ISO 7240-12).", estilo_lista)
    nova_apos("[[FIM:linear_fumaca]]", estilo_normal)
    nova_apos("[[FIM:aspiracao|linear_fumaca]]", estilo_normal)

    original._p.getparent().remove(original._p)
    print("  [7] parágrafo de teto alto (>8 m) dividido em 4 + marcadores aspiracao/linear_fumaca.")


def inserir_marcadores_zonas_deteccao(doc) -> None:
    # VGA / chuveiros
    primeiro = motor.paragrafo_contendo(doc, "Módulo de monitoramento de VGA:")
    ultimo = motor.paragrafo_contendo(doc, "Válvula de governo ou chave de fluxo do sistema de chuveiros automáticos.")
    motor.inserir_marcadores_em_torno(primeiro, ultimo, "chuveiros")

    # Válvula de Dilúvio + ECPI / supressao (contíguos no modelo original)
    primeiro = motor.paragrafo_contendo(doc, "Módulo de monitoramento de Válvula de Dilúvio:")
    ultimo = motor.paragrafo_contendo(doc, "Módulo de monitoramento de ECPI;")
    motor.inserir_marcadores_em_torno(primeiro, ultimo, "supressao")

    # tratamento de ar / duto
    primeiro = motor.paragrafo_contendo(doc, "Sistema de tratamento de ar (detecção em duto):")
    ultimo = motor.paragrafo_contendo(doc, "Detectores de duto do sistema de tratamento de ar;")
    motor.inserir_marcadores_em_torno(primeiro, ultimo, "duto")

    # túnel
    p = motor.paragrafo_contendo(doc, "Túnel de comunicação entre edificações.")
    motor.inserir_marcadores_em_torno(p, p, "tunel")

    print("  [8] marcadores inseridos em VGA/chuveiros, Válvula de Dilúvio+ECPI/supressão, duto e túnel.")


def inserir_marcador_zona_controle_fumaca(doc) -> None:
    p = motor.paragrafo_contendo(doc, "Uma zona de detecção deve estar completamente contida dentro de uma única zona de controle de fumaça.")
    motor.inserir_marcadores_em_torno(p, p, "controle_fumaca")
    print("  [8b] marcador controle_fumaca inserido na frase de Zonas de detecção (núcleo).")


def inserir_marcadores_desenhos_instalacao(doc) -> None:
    alvos = [
        ("Projetos que indiquem a instalação de detectores lineares de fumaça", "linear_fumaca"),
        ("Projetos que indiquem a instalação de detectores de chama", "chama"),
        ("Projetos que indiquem a instalação de componentes utilizando caminhos de transmissão por rádio", "wireless"),
        ("Projetos que indiquem a instalação de detectores de fumaça por aspiração", "aspiracao"),
    ]
    for trecho, chave in alvos:
        p = motor.paragrafo_contendo(doc, trecho)
        motor.inserir_marcadores_em_torno(p, p, chave)
    print("  [9] marcadores inseridos nos 4 parágrafos condicionais de DESENHOS DE INSTALAÇÃO.")


def inserir_marcador_chama_grade_aberta(doc) -> None:
    p = motor.paragrafo_contendo(doc, "Onde detectores de chama são utilizados, eles devem ser instalados acima e abaixo do teto de grade aberta.")
    motor.inserir_marcadores_em_torno(p, p, "chama")
    print('  [10] marcador chama inserido em "Aplicação em grades abertas de teto".')


def inserir_marcadores_classe_cap7(doc) -> None:
    mapeamento = [
        ("Classe A: Circuito em anel (com retorno ao ECI)", "infra_classe_a"),
        ("Classe X: Circuito em anel onde cada dispositivo possui", "infra_classe_x"),
        ("Classe B: Circuito sem retorno (radial).", "infra_classe_b"),
    ]
    for trecho, chave in mapeamento:
        p = motor.paragrafo_contendo(doc, trecho)
        motor.inserir_marcadores_em_torno(p, p, chave)
    print("  [11] marcadores infra_classe_a/x/b inseridos no resumo de Classificação dos Caminhos de Transmissão (cap. 7).")


def main():
    if not motor.MODELO_ORIGINAL.exists():
        raise SystemExit(f"Modelo original não encontrado em {motor.MODELO_ORIGINAL}")

    doc = Document(str(motor.MODELO_ORIGINAL))
    paras_antes = len(doc.paragraphs)
    print(f"Modelo original: {paras_antes} parágrafos, {len(doc.tables)} tabelas.")
    print()

    corrigir_titulo_capitulo_14(doc)
    remover_capitulos_fonte_redundantes(doc)
    tornar_referencias_explicitas(doc)
    corrigir_numeracao_zonas_deteccao(doc)
    corrigir_estilo_intro_documentacao(doc)
    ligar_atualizacao_de_campos(doc)
    dividir_paragrafo_teto_alto(doc)
    inserir_marcadores_zonas_deteccao(doc)
    inserir_marcador_zona_controle_fumaca(doc)
    inserir_marcadores_desenhos_instalacao(doc)
    inserir_marcador_chama_grade_aberta(doc)
    inserir_marcadores_classe_cap7(doc)
    templatizar_cliente_empreendimento(doc)
    templatizar_corpo_bombeiros(doc)

    doc.save(str(motor.MODELO_PREPARADO))
    paras_depois = len(Document(str(motor.MODELO_PREPARADO)).paragraphs)
    print()
    print(f"Gravado em {motor.MODELO_PREPARADO} — {paras_depois} parágrafos (antes: {paras_antes}).")


if __name__ == "__main__":
    main()
