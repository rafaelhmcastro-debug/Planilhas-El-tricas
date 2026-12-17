"""Exportação para PDF conforme a tabela de plotagem do formato PREVENT."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy

# plotagem conforme a TABELA DE PLOTAGEM do formato PREVENT (cor ACI -> cor de pena e espessura)
from ezdxf import colors as _colors
PENAS = {1: ("BLACK", 0.13), 2: ("BLACK", 0.18), 3: ("BLACK", 0.25), 4: ("BLACK", 0.35), 5: ("BLACK", 0.50),
         7: ("BLACK", 0.18), 9: (252, 0.15), 10: ("RED", 0.25), 42: (44, 0.20), 50: ("YELLOW", 0.20),
         94: (94, 0.20), 130: ("MAGENTA", 0.18), 150: (150, 0.15), 160: ("BLUE", 0.15), 250: ("BLACK", 0.13),
         251: (251, 0.15)}
_NOME = {"BLACK": "#000000", "RED": "#ff0000", "YELLOW": "#ffff00", "MAGENTA": "#ff00ff", "BLUE": "#0000ff"}
_HEX2ACI = {}
for aci in range(255, 0, -1):
    r, g, b = _colors.aci2rgb(aci)
    _HEX2ACI[f"#{r:02x}{g:02x}{b:02x}"] = aci
_HEX2ACI["#ffffff"] = 7


def _pena(aci):
    if aci not in PENAS:
        return None
    cor, lw = PENAS[aci]
    if isinstance(cor, int):
        r, g, b = _colors.aci2rgb(cor)
        cor = f"#{r:02x}{g:02x}{b:02x}"
    else:
        cor = _NOME[cor]
    return cor, lw


def _override(entity, props):
    aci = _HEX2ACI.get(props.color[:7].lower())
    if aci == 7 or props.color[:7].lower() in ("#000000",):
        aci = 7
    pena = _pena(aci) if aci else None
    if pena:
        props.color, props.lineweight = pena[0], pena[1]
    elif aci == 6:
        props.color, props.lineweight = "#c000c0", 0.18
    elif aci == 8:
        props.color, props.lineweight = "#808080", 0.13




def exportar_pdf(doc, caminho):
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, lineweight_scaling=1.0)
    nomes = sorted((l.name for l in doc.layouts if l.name.startswith("FL-")))
    with PdfPages(caminho) as pdf:
        for nome in nomes:
            lay = doc.layouts.get(nome)
            fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
            ax = fig.add_axes([0, 0, 1, 1])
            fe = Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg)
            fe.push_property_override_function(_override)
            fe.draw_layout(lay, finalize=True)
            ax.set_xlim(0, 420)
            ax.set_ylim(0, 297)
            ax.set_aspect("equal")
            ax.axis("off")
            pdf.savefig(fig)
            plt.close(fig)
    return caminho
