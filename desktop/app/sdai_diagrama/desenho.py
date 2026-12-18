"""Primitivas de desenho e estilo (padrão PREVENT: ref. DE-EI-0005 / DR-EI-0013)."""
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from .catalogo import CAMPO_BORNES, CAMPO_NOTA, chaves

LAYERS = {
    "DIA_1": (2, "Continuous"), "DIA_TX": (2, "Continuous"), "DIA_TX1": (3, "Continuous"),
    "DIA_AREA": (3, "PHANTOM"), "DIA_FIO-LI": (4, "Continuous"), "DIA_FIO-NAC": (3, "Continuous"),
    "DIA_FIO-AL": (6, "Continuous"), "DIA_FIO-CP": (1, "Continuous"), "DIA_RFL": (1, "Continuous"),
    "DIA_CONT": (4, "Continuous"), "DIA_TIT": (5, "Continuous"), "TEXTO3": (4, "Continuous"),
    "SDAI-TEXTO": (7, "Continuous"), "SDAI-TABELA": (7, "Continuous"),
}


def preparar_camadas(doc):
    for name, (color, lt) in LAYERS.items():
        if name not in doc.layers:
            lay_ = doc.layers.add(name, color=color)
            lay_.dxf.linetype = lt
    if "FIRE" not in doc.styles:
        doc.styles.add("FIRE", font="romans.shx")
    doc.header["$LTSCALE"] = 0.5
    doc.header["$PSLTSCALE"] = 1


H_DISP = 1.6     # texto dentro dos dispositivos
H_ROT = 2.0      # rótulos de circuito / local
H_PEQ = 1.3      # bornes e chaves


def T(sp, s, x, y, h=2.5, al=TA.LEFT, layer="SDAI-TEXTO", color=None, style="FIRE"):
    att = {"height": h, "style": style, "layer": layer}
    if color is not None:
        att["color"] = color
    sp.add_text(s, dxfattribs=att).set_placement((x, y), align=al)


def L(sp, p1, p2, layer="SDAI-TEXTO", color=None):
    att = {"layer": layer}
    if color is not None:
        att["color"] = color
    sp.add_line(p1, p2, dxfattribs=att)


def PL(sp, pts, layer, closed=False):
    sp.add_lwpolyline(pts, close=closed, dxfattribs={"layer": layer})


def R(sp, x1, y1, x2, y2, layer="SDAI-TEXTO"):
    PL(sp, [(x1, y1), (x2, y1), (x2, y2), (x1, y2)], layer, True)


def SQ(sp, x, y, a=1.3, layer="DIA_1"):
    R(sp, x - a / 2, y - a / 2, x + a / 2, y + a / 2, layer)


DYW = 9.0        # afastamento dos condutores (+ acima, - abaixo) em relação ao eixo dos dispositivos
PASSO = 27


# ---------------------------------------------------------------- elementos de circuito
def continuacao(sp, x, yc, num, lado="ini", dy=DYW):
    """círculo numerado + colchete sobre o par de condutores (ponto de continuação)"""
    sp.add_circle((x, yc), 3.2, dxfattribs={"layer": "DIA_CONT"})
    T(sp, str(num), x, yc, 2.2, TA.MIDDLE_CENTER, "DIA_TX1")
    xb = x + 4.5 if lado == "ini" else x - 4.5
    d = 1.0 if lado == "ini" else -1.0
    PL(sp, [(xb + d, yc + dy + 1.2), (xb, yc + dy + 1.2), (xb, yc - dy - 1.2), (xb + d, yc - dy - 1.2)], "DIA_CONT")
    return xb


def id_cabo(sp, x, yc, tag, dy=DYW):
    """elipse de identificação do cabo sobre o par, com tag em linha de chamada"""
    sp.add_ellipse((x, yc), major_axis=(0, dy + 1.8), ratio=1.1 / (dy + 1.8), dxfattribs={"layer": "DIA_RFL"})
    yt = yc + dy + 1.8
    PL(sp, [(x, yt), (x, yt + 2.5), (x + 6, yt + 2.5)], "DIA_RFL")
    T(sp, tag, x + 0.5, yt + 3.0, H_ROT, TA.LEFT, "DIA_TX")


def vm_pt(sp, x, yc, fio, dy=DYW):
    T(sp, "VM", x, yc + dy + 0.8, H_DISP, TA.BOTTOM_CENTER, "DIA_1")
    T(sp, "PT", x, yc - dy - 0.8, H_DISP, TA.TOP_CENTER, "DIA_1")


def elr_fim(sp, x, yc, rotulo, fio):
    """resistor de fim de linha ligado entre + e - no fim do circuito"""
    L(sp, (x, yc + DYW), (x, yc + 2.2), fio)
    R(sp, x - 1.0, yc - 2.2, x + 1.0, yc + 2.2, "DIA_1")
    L(sp, (x, yc - 2.2), (x, yc - DYW), fio)
    T(sp, rotulo, x + 2.2, yc, H_DISP, TA.MIDDLE_LEFT, "DIA_1")


# ---------------------------------------------------------------- desenho dos dispositivos
# cada função devolve a posição x do borne (+) e (-) para o condutor descer/subir em "V"
def d_detector(sp, x, yc, tag, end):
    r = 7.0
    sp.add_circle((x, yc), r, dxfattribs={"layer": "DIA_1"})
    for sx in (-2.6, 2.6):
        for sy in (-4.2, 4.2):
            SQ(sp, x + sx, yc + sy)
    T(sp, "+", x - 1.6, yc + 4.2, H_PEQ, TA.MIDDLE_LEFT, "DIA_1")
    T(sp, "-", x - 1.6, yc - 4.2, H_PEQ, TA.MIDDLE_LEFT, "DIA_1")
    T(sp, tag, x, yc + 0.4, H_DISP, TA.BOTTOM_CENTER, "DIA_1")
    T(sp, end, x, yc - 0.4, H_PEQ, TA.TOP_CENTER, "DIA_1")
    return (x - 2.6, yc + 4.2), (x - 2.6, yc - 4.2)


def d_caixa(sp, x, yc, tag, linha2, bp, bn, w=12.0, h=10.0, campo=None):
    R(sp, x - w / 2, yc - h / 2, x + w / 2, yc + h / 2, "DIA_1")
    xt = x - w / 2 + 3.5
    SQ(sp, xt, yc + h / 2)
    SQ(sp, xt, yc - h / 2)
    T(sp, bp, xt + 1.1, yc + h / 2 - 1.5, H_PEQ * 0.9, TA.MIDDLE_LEFT, "DIA_1")
    T(sp, bn, xt + 1.1, yc - h / 2 + 1.5, H_PEQ * 0.9, TA.MIDDLE_LEFT, "DIA_1")
    T(sp, tag, x, yc + 0.3, H_DISP, TA.BOTTOM_CENTER, "DIA_1")
    T(sp, linha2, x, yc - 0.5, H_PEQ, TA.TOP_CENTER, "DIA_1")
    if campo:
        for xx, nome in campo:
            SQ(sp, x + xx, yc + h / 2)
            T(sp, nome, x + xx, yc + h / 2 - 1.2, H_PEQ * 0.85, TA.TOP_CENTER, "DIA_1")
    return (xt, yc + h / 2), (xt, yc - h / 2)


def d_isolador(sp, x, yc, tag):
    R(sp, x - 6, yc - DYW - 2, x + 6, yc + DYW + 2, "DIA_1")
    for xx in (-6, 6):
        SQ(sp, x + xx, yc + DYW)
        SQ(sp, x + xx, yc - DYW)
    T(sp, "T2", x - 4.8, yc + DYW, H_PEQ * 0.9, TA.MIDDLE_LEFT, "DIA_1")
    T(sp, "T1", x - 4.8, yc - DYW, H_PEQ * 0.9, TA.MIDDLE_LEFT, "DIA_1")
    T(sp, "T4", x + 4.8, yc + DYW, H_PEQ * 0.9, TA.MIDDLE_RIGHT, "DIA_1")
    T(sp, "T3", x + 4.8, yc - DYW, H_PEQ * 0.9, TA.MIDDLE_RIGHT, "DIA_1")
    T(sp, "ISO-X", x, yc + 0.4, H_DISP, TA.BOTTOM_CENTER, "DIA_1")
    T(sp, tag, x, yc - 0.4, H_PEQ, TA.TOP_CENTER, "DIA_1")


def d_avisador(sp, x, yc, tag, modelo="P2RL"):
    # w=14 (igual aos módulos): a tag cresceu de "AV-01" para "{circuito}AVnn" (ex. "NAC-RAV01"),
    # w=11 não comportava o texto sem a linha do contorno cortá-lo (verifica.verificar).
    pos = d_caixa(sp, x, yc, tag, modelo, "+", "-", w=14, h=10)
    PL(sp, [(x + 2.6, yc + 4.2), (x + 4.6, yc + 4.2), (x + 3.6, yc + 2.4)], "DIA_1", True)
    return pos




def dispositivo(sp, tipo, x, yc, tag, end, campo, fio):
    """desenha o dispositivo e o laço passando por ele; devolve (x_entrada, x_saida) dos condutores"""
    yp, yn = yc + DYW, yc - DYW
    if tipo == "ISO":
        d_isolador(sp, x, yc, tag)
        return x - 6.65, x + 6.65
    if tipo in ("DF", "DT"):
        (xp, ypt), (xn, ynt) = d_detector(sp, x, yc, tag, end)
    elif tipo == "AM":
        (xp, ypt), (xn, ynt) = d_caixa(sp, x, yc, tag, end, "2", "1")
    elif tipo == "AV":
        (xp, ypt), (xn, ynt) = d_avisador(sp, x, yc, tag, end or "P2RL")
    else:
        (xp, ypt), (xn, ynt) = d_caixa(sp, x, yc, tag, end, "T2", "T1", w=14, campo=CAMPO_BORNES[tipo])
    # condutor + desce em V até o borne (+); condutor - sobe em V até o borne (-)
    PL(sp, [(xp - 2.6, yp), (xp, ypt + 0.65), (xp + 2.6, yp)], fio)
    PL(sp, [(xn - 2.6, yn), (xn, ynt - 0.65), (xn + 2.6, yn)], fio)
    if end and tipo != "AV":
        ch = chaves(end)
        if ch:
            T(sp, ch, x, yn - 1.6, H_PEQ, TA.TOP_CENTER, "DIA_1")
    if campo:
        cod, desc = campo
        xf = x + 3.9                      # centro dos bornes de campo
        yb = yp + 5.0
        w = 12 if cod != "NAC-R" else 14
        nota = CAMPO_NOTA[tipo]
        hb = 8 if nota else 6
        R(sp, xf - w / 2, yb, xf + w / 2, yb + hb, "DIA_1")
        T(sp, cod, xf, yb + (5.2 if nota else 3), H_DISP if len(cod) < 5 else H_PEQ, TA.MIDDLE_CENTER, "DIA_1")
        if nota:
            T(sp, nota, xf, yb + 1.9, H_PEQ * 0.85, TA.MIDDLE_CENTER, "DIA_1")
        T(sp, desc, xf, yb + hb + 1.2, H_PEQ, TA.BOTTOM_CENTER, "DIA_TX1")
        for xx, _ in CAMPO_BORNES[tipo]:
            L(sp, (x + xx, yc + 5.65), (x + xx, yb), "DIA_FIO-CP" if cod != "NAC-R" else "DIA_FIO-NAC")
    return xp - 2.6, xp + 2.6


def faixa(sp, itens, x0, yc, fio, cont_ini, cont_fim, area, tag_cabo, texto_ini="", texto_fim="", elr=None):
    """um trecho de circuito: continuação, identificação do cabo, dispositivos com o par passando por eles,
    retângulo da área e continuação no fim (ou ELR). Devolve o x final."""
    yp, yn = yc + DYW, yc - DYW
    xw = continuacao(sp, x0, yc, cont_ini, "ini") if cont_ini is not None else x0
    xs = [x0 + 34 + i * PASSO for i in range(len(itens))]
    xend = xs[-1] + 14
    # condutores entre dispositivos
    cursor = xw
    for x, it in zip(xs, itens):
        a, b_ = dispositivo(sp, it[0], x, yc, it[2], it[1], it[4], fio)
        L(sp, (cursor, yp), (a, yp), fio)
        L(sp, (cursor, yn), (a, yn), fio)
        cursor = b_
    L(sp, (cursor, yp), (xend, yp), fio)
    L(sp, (cursor, yn), (xend, yn), fio)
    id_cabo(sp, x0 + 13, yc, tag_cabo)
    vm_pt(sp, x0 + 21.5, yc, fio)
    ybot = yn - 6.0
    if elr:
        elr_fim(sp, xend, yc, elr, fio)
        xbox = xend + 28
    else:
        continuacao(sp, xend + 4.5, yc, cont_fim, "fim")
        xbox = xend + 10
    # área
    ytop = yp + 24
    PL(sp, [(x0 + 8, ybot), (xbox, ybot), (xbox, ytop), (x0 + 8, ytop)], "DIA_AREA", True)
    l1, l2 = area
    T(sp, l1, x0 + 9.5, ytop - 1.2, H_ROT * 0.9, TA.TOP_LEFT, "DIA_TX1")
    T(sp, l2, x0 + 9.5, ytop - 3.8, H_ROT * 0.9, TA.TOP_LEFT, "DIA_TX1")
    # textos de origem/destino abaixo da área
    if texto_ini:
        T(sp, texto_ini, x0 - 3.2, ybot - 1.5, H_DISP, TA.TOP_LEFT, "DIA_TX1")
    if texto_fim and not elr:
        T(sp, texto_fim, xend + 10, ybot - 1.5, H_DISP, TA.TOP_RIGHT, "DIA_TX1")
    return xend


def titulo_secao(sp, txt, x, y):
    T(sp, txt, x, y, 3.0, TA.LEFT, "DIA_TIT")
    L(sp, (x, y - 1.2), (x + len(txt) * 2.45, y - 1.2), "DIA_TIT")
