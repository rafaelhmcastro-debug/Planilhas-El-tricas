"""
Testes de fumaça do motor de remoção condicional, contra o modelo já
preparado (`memorial_descritivo_SDAI_modelo.docx`). Não é o lugar definitivo
dos testes automatizados do projeto (isso vem na próxima fase, junto com o
ORM/router/wizard) — é só a prova de que o motor funciona antes de seguir.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx import Document  # noqa: E402

import motor_memorial_sdai as motor  # noqa: E402

TODAS_SOLUCOES = {
    "fumaca_pontual", "aspiracao", "linear_fumaca", "calor_pontual", "linear_calor", "chama",
    "combinados", "acionadores", "aviso_sonoro", "aviso_visual", "duto", "supressao", "chuveiros",
    "controle_fumaca", "monit_remoto", "interfaces", "fonte_aux", "wireless", "tunel",
    "infra_topologia_aberta", "infra_topologia_anel", "infra_topologia_redundante",
    "infra_classe_a", "infra_classe_b", "infra_classe_x", "infra_classe_w",
    "infra_bandejas", "infra_eletrodutos", "infra_aparente",
}
TODOS_DOCUMENTOS = {
    "memorial_descritivo", "lista_materiais", "lista_equipamentos", "folha_dados",
    "desenhos_instalacao", "diagrama_rede", "memoria_calculo_baterias", "isometrico_aspiracao",
}


def _gerar(solucoes, documentos):
    mapa = motor.carregar_mapa()
    doc = Document(str(motor.MODELO_PREPARADO))
    relatorio = motor.gerar_a_partir_da_selecao(doc, mapa, solucoes, documentos)
    return doc, relatorio


def _titulos(doc, nivel=None):
    return {p.text.strip() for p in doc.paragraphs if (nivel is None and motor.nivel_titulo(p)) or motor.nivel_titulo(p) == nivel}


def cenario_1_tudo_selecionado():
    print("=== Cenário 1: tudo selecionado ===")
    doc, rel = _gerar(TODAS_SOLUCOES, TODOS_DOCUMENTOS)
    assert not rel["removidos"], f"nada deveria ser removido, mas saiu: {rel['removidos']}"
    assert motor.nenhum_marcador_sobrou(doc), "sobrou marcador [[SE:/[[FIM: no texto!"
    titulos = _titulos(doc)
    for esperado in ("Detector de fumaça por aspiração", "Detector linear de fumaça", "Detector de chama",
                      "Topologia aberta", "Classe W", "Bandejas:"):
        assert any(motor.normalizar(t) == motor.normalizar(esperado) for t in titulos), f"faltou título: {esperado}"
    buffer = "/tmp/claude-0/sdai_cenario1.docx"
    doc.save(buffer)
    Document(buffer)  # reabre pra confirmar que não corrompeu nada
    print("  OK — nenhum título removido, nenhum marcador sobrou, arquivo reabre sem erro.")


def cenario_2_nada_selecionado():
    print("=== Cenário 2: nada selecionado (só núcleo) ===")
    doc, rel = _gerar(set(), {"memorial_descritivo"})
    assert motor.nenhum_marcador_sobrou(doc), "sobrou marcador [[SE:/[[FIM: no texto!"
    titulos = {motor.normalizar(t) for t in _titulos(doc)}
    for removido_esperado in ("Detector de fumaça por aspiração", "Detector linear de fumaça", "Detector de chama",
                               "Detectores automáticos de incêndio", "Topologia aberta", "Classe A", "Classe W",
                               "Bandejas:", "Avisadores de alarme de incêndio", "Avisadores visuais"):
        assert motor.normalizar(removido_esperado) not in titulos, f"não deveria sobrar: {removido_esperado}"
    for mantido_esperado in ("OBJETIVO", "Documentos de referência", "Critérios de projeto", "Infraestrutura", "Comissionamento"):
        assert motor.normalizar(mantido_esperado) in titulos, f"não deveria ter sumido: {mantido_esperado}"
    buffer = "/tmp/claude-0/sdai_cenario2.docx"
    doc.save(buffer)
    Document(buffer)
    print(f"  OK — {len(rel['removidos'])} capítulos/subcapítulos opcionais removidos, núcleo intacto, arquivo reabre sem erro.")


def cenario_3_so_aspiracao():
    print("=== Cenário 3: só aspiração selecionada ===")
    doc, rel = _gerar({"aspiracao"}, {"memorial_descritivo", "isometrico_aspiracao"})
    assert motor.nenhum_marcador_sobrou(doc), "sobrou marcador [[SE:/[[FIM: no texto!"
    titulos = {motor.normalizar(t) for t in _titulos(doc)}
    assert motor.normalizar("Detector de fumaça por aspiração") in titulos, "aspiração deveria ter sobrevivido"
    assert motor.normalizar("ISOMETRICO DO SISTEMA DE ASPIRAÇÃO DE AR") in titulos, "isométrico deveria ter sobrevivido (aspiracao + checklist marcados)"
    for removido_esperado in ("Detector linear de fumaça", "Detector de chama", "Topologia em Malha (Mesh - Wireless)",
                               "Caminho de transmissão por rádio (wireless)"):
        assert motor.normalizar(removido_esperado) not in titulos, f"não deveria sobrar: {removido_esperado}"
    # DESENHOS DE INSTALAÇÃO: a frase de aspiração sobrevive, as de linear/chama/wireless não.
    texto_desenhos = motor.normalizar("\n".join(p.text for p in doc.paragraphs))
    assert motor.normalizar("detectores de fumaça por aspiração devem conter") in texto_desenhos
    assert motor.normalizar("detectores lineares de fumaça devem conter") not in texto_desenhos
    assert motor.normalizar("instalação de detectores de chama devem conter") not in texto_desenhos
    assert motor.normalizar("caminhos de transmissão por rádio devem também apresentar") not in texto_desenhos
    # parágrafo de teto alto: bullet de aspiração sobrevive, bullet linear não.
    assert motor.normalizar("detectores de fumaça por aspiração (ver ABNT NBR ISO 7240-20)") in texto_desenhos
    assert motor.normalizar("feixe óptico transmitido (ver ISO 7240-12)") not in texto_desenhos
    buffer = "/tmp/claude-0/sdai_cenario3.docx"
    doc.save(buffer)
    Document(buffer)
    print("  OK — aspiração sobrevive (capítulo + isométrico + trechos marcados), linear/chama/wireless saem, arquivo reabre sem erro.")


def cenario_bonus_isometrico_sem_aspiracao():
    print("=== Bônus: isométrico marcado no checklist, mas SEM aspiração selecionada ===")
    doc, rel = _gerar(set(), {"memorial_descritivo", "isometrico_aspiracao"})
    titulos = {motor.normalizar(t) for t in _titulos(doc)}
    assert motor.normalizar("ISOMETRICO DO SISTEMA DE ASPIRAÇÃO DE AR") not in titulos, \
        "isométrico não pode sobreviver sem a solução aspiracao, mesmo marcado no checklist"
    print("  OK — isométrico sai mesmo marcado, porque aspiracao não foi selecionada (exige_tambem_solucao).")


if __name__ == "__main__":
    if not motor.MODELO_PREPARADO.exists():
        raise SystemExit("Rode ferramentas/preparar_modelo.py antes.")
    cenario_1_tudo_selecionado()
    cenario_2_nada_selecionado()
    cenario_3_so_aspiracao()
    cenario_bonus_isometrico_sem_aspiracao()
    print()
    print("Todos os cenários passaram.")
