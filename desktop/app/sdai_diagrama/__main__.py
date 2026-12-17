"""Linha de comando.

    python -m sdai_diagrama                       abre a janela
    python -m sdai_diagrama modelo entrada.xlsx    cria a planilha modelo
    python -m sdai_diagrama gerar entrada.xlsx saida/
"""
import sys

from . import gerar_projeto, criar_modelo


def main(argv):
    if not argv:
        from .janela import abrir
        abrir()
        return 0
    cmd = argv[0]
    if cmd == "modelo" and len(argv) >= 2:
        criar_modelo(argv[1], exemplo="--vazio" not in argv)
        print(f"Planilha modelo criada: {argv[1]}")
        return 0
    if cmd == "gerar" and len(argv) >= 3:
        r = gerar_projeto(argv[1], argv[2], pdf="--sem-pdf" not in argv)
        return 1 if r["erros"] else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
