"""Módulo de diagrama trifilar de SDAI para o Calc 54.

Uso no programa:
    from sdai_diagrama import gerar_projeto
    r = gerar_projeto("entrada.xlsx", "pasta_saida")
    r["dxf"], r["pdf"], r["erros"], r["avisos"], r["problemas"]
"""
import os

from .dados import ler_planilha, validar, ErroEntrada
from .modelo import criar_modelo

__all__ = ["gerar_projeto", "criar_modelo", "ErroEntrada"]


def gerar_projeto(planilha, pasta, nome=None, pdf=True, log=print):
    from .gerador import Gerador
    from .plot import exportar_pdf
    from .verifica import verificar

    log(f"Lendo {planilha}")
    dados = ler_planilha(planilha)
    erros, avisos = validar(dados)
    for a in avisos:
        log(f"AVISO: {a}")
    if erros:
        for e in erros:
            log(f"ERRO: {e}")
        return {"dxf": None, "pdf": None, "erros": erros, "avisos": avisos, "problemas": []}
    nome = nome or f"Diagrama trifilar SDAI {dados['projeto']['documento']}"
    log(f"Gerando folhas ({dados['projeto']['tecnologia']}, {len(dados['slc'])} dispositivos no SLC, "
        f"{len(dados['avisadores'])} avisadores)")
    g = Gerador(dados)
    dxf = g.gerar(pasta, nome)
    log(f"DXF: {dxf} ({len(g.folhas)} folhas)")
    problemas = verificar(g.doc)
    for f, p in problemas:
        log(f"VERIFICAÇÃO {f}: {p}")
    if not problemas:
        log("Verificação de desenho: nenhum texto sobreposto, cortado ou fora da área útil.")
    caminho_pdf = None
    if pdf:
        caminho_pdf = exportar_pdf(g.doc, os.path.join(pasta, nome + ".pdf"))
        log(f"PDF: {caminho_pdf}")
    return {"dxf": dxf, "pdf": caminho_pdf, "erros": [], "avisos": avisos, "problemas": problemas,
            "folhas": [t for _, t in g.folhas]}
