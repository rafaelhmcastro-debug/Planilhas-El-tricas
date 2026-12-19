"""Primitivas de desenho e estilo (padrão PREVENT: ref. DE-EI-0005 / DR-EI-0013)."""
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from .catalogo import CAMPO_BORNES, MODELOS_FIO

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
H_TAG_MIN = 1.4  # altura mínima da tag no círculo do detector — nunca menor que isso

CAR_TAG_BASE = 7  # nº de caracteres que cabem em H_DISP no círculo do detector (ex.: "L1DT059")


def altura_tag(tag, altura_base=H_DISP, caracteres_base=CAR_TAG_BASE, minimo=H_TAG_MIN):
    """Altura do texto da tag dentro do círculo do detector (r = 7 mm): `altura_base` (1,6 mm)
    cabe até `caracteres_base` caracteres (ex.: "L1DT059", laço de 1 dígito); tag mais longa
    (laço de 2 dígitos ou mais) reduz proporcionalmente, nunca abaixo de `minimo` (1,4 mm) —
    reduzir mais que isso corta o texto ou o faz sobrepor o círculo (ver `verifica.verificar`)."""
    if len(tag) <= caracteres_base:
        return altura_base
    return max(minimo, round(altura_base * caracteres_base / len(tag), 2))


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
    T(sp, tag, x, yc + 0.4, altura_tag(tag), TA.BOTTOM_CENTER, "DIA_1")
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


def _modelo_fio(modelo):
    """Devolve a chave de `catalogo.MODELOS_FIO` cujo nome aparece em `modelo` (sem caixa),
    ou None se nenhuma bater — qualquer outro modelo (inclusive outros MM, como o FMM-1)
    segue o desenho por borne de sempre (`d_caixa`)."""
    if not modelo:
        return None
    alvo = modelo.upper()
    for chave in MODELOS_FIO:
        if chave.upper() in alvo:
            return chave
    return None


def d_caixa_fios(sp, x, yc, tag, linha2, pontos, w=14.0, h=10.0):
    """Mini módulo sem bornes físicos — fiação por rabichos coloridos (ex.: FMM-101, manual
    SLC 51253PO fig. 6.3: `catalogo.MODELOS_FIO`). `pontos`: lista de (nome, cor ACI, função);
    os 2 primeiros ficam no topo (entrada SLC), os demais embaixo (IDC de campo). Cada rabicho
    termina num rótulo "{nome} {função}" na cor do fio — a cor sozinha não basta porque o PDF
    sai em preto e branco pela tabela de penas (`plot.py`), por isso o texto também diz o nome
    do fio. Devolve os mesmos pontos de conexão de `d_caixa` (entrada/saída do par SLC), pro
    laço continuar passando pela caixa normalmente.

    [CONHECIDO] um FMM-101 que TAMBÉM tenha equipamento conectado preenchido (TAG/Descrição)
    desenha os rabichos daqui junto com o símbolo de equipamento conectado (`simbolo_contato_na`,
    ver `dispositivo`) no mesmo espaço compacto acima/abaixo do módulo — pode sobrepor. Os dois
    são provisórios (ver CLAUDE.md §11, pendência 1); ajustar junto quando entrar o símbolo
    real da NBR 17240 Anexo A. Até lá, se isso ocorrer na prática, conferir o PDF da folha."""
    R(sp, x - w / 2, yc - h / 2, x + w / 2, yc + h / 2, "DIA_1")
    T(sp, tag, x, yc + 0.3, H_DISP, TA.BOTTOM_CENTER, "DIA_1")
    T(sp, linha2, x, yc - 0.5, H_PEQ, TA.TOP_CENTER, "DIA_1")
    xt = x - w / 2 + 2.0
    topo, baixo = pontos[:2], pontos[2:]
    # Os rabichos passam por cima/baixo do par SLC principal que atravessa o dispositivo em
    # yc ± DYW (9 mm) — por isso sobem/descem até bem além desse nível (igual ao equipamento
    # conectado dos módulos de borne, que também sobe acima do par antes de rotular). Bem
    # afastados em x também (texto largo — "VM SLC+" tem uns 7 mm — senão a linha do 2º
    # rabicho passa por cima do texto do 1º mesmo os dois ficando em alturas diferentes).
    # xt ± 2.6 é por onde passa o "V" do par principal entrando/saindo da caixa (mesmo xt
    # devolvido no fim desta função, igual a d_caixa) — os rabichos partem de mais longe
    # (xt + 4.0 em diante) pra não nascerem em cima desse "V".
    for i, (nome, cor, funcao) in enumerate(topo):
        xx = xt + 4.0 + i * 9.0
        ylead = yc + h / 2 + 6.0 + i * 3.5
        L(sp, (xx, yc + h / 2), (xx, ylead), "DIA_1", color=cor)
        T(sp, f"{nome} {funcao}", xx + 0.6, ylead + 1.0, H_PEQ * 0.85, TA.BOTTOM_LEFT, "DIA_1", color=cor)
    for i, (nome, cor, funcao) in enumerate(baixo):
        # Embaixo não dá pra descer além do par principal como em cima dá pra subir: logo
        # abaixo dele (yc - DYW) vem o retângulo tracejado da área (`faixa`, ybot), com pouca
        # folga. Os dois rabichos ficam então numa faixa estreita entre a caixa e o par
        # principal, lado a lado em x (sem escalonar em y, que aqui não cabe).
        xx = xt + 4.0 + i * 9.0
        ylead = yc - h / 2 - 2.0
        L(sp, (xx, yc - h / 2), (xx, ylead), "DIA_1", color=cor)
        T(sp, f"{nome} {funcao}", xx + 0.6, ylead - 0.3, H_PEQ * 0.85, TA.TOP_LEFT, "DIA_1", color=cor)
    return (xt, yc + h / 2), (xt, yc - h / 2)


# ---------------------------------------------------------------- equipamento conectado
# Símbolos provisórios (estilo IEC 60617), cada um numa função própria pra facilitar a troca
# pelos símbolos reais da NBR 17240 Anexo A quando a imagem do anexo chegar (CLAUDE.md §11,
# pendência 1 — nunca inventar o símbolo da norma de memória). Só desenhados quando TAG ou
# Descrição do equipamento conectado estiverem preenchidos (ver gerador.Gerador.item/dispositivo).
def simbolo_contato_na(sp, xf, yb, w=12.0, h=8.0):
    """Contato NA (normalmente aberto) em série no IDC, com o ELR 47 kΩ no topo — equipamento
    conectado do módulo de monitoração (MM/FMM-1 e variantes por borne). Caixa w x h a partir
    do canto inferior central (xf, yb)."""
    R(sp, xf - w / 2, yb, xf + w / 2, yb + h, "DIA_1")
    ym = yb + h * 0.32
    L(sp, (xf, yb + 0.6), (xf, ym - 1.3), "DIA_1")
    SQ(sp, xf, ym - 1.3)
    L(sp, (xf, ym - 0.65), (xf - 1.1, ym - 0.05), "DIA_1")
    L(sp, (xf - 1.1, ym - 0.05), (xf + 1.1, ym + 0.95), "DIA_1")
    SQ(sp, xf, ym + 1.3)
    yelr = yb + h * 0.78
    L(sp, (xf, ym + 1.95), (xf, yelr - 1.3), "DIA_1")
    R(sp, xf - 1.1, yelr - 1.3, xf + 1.1, yelr + 1.3, "DIA_1")
    L(sp, (xf, yelr + 1.3), (xf, yb + h - 0.4), "DIA_1")
    return w, h


def simbolo_carga_generica(sp, xf, yb, w=14.0, h=8.0):
    """Carga genérica na saída do módulo de controle (MC/FCM-1, bornes T6/T7), quando ele NÃO
    é origem de um circuito NAC modelado — esse caso já é desenhado pela fiação do próprio
    circuito (ver `gerador.desenhar_nacs`/`bloco_modulo`), então aqui só entra o "standalone"."""
    R(sp, xf - w / 2, yb, xf + w / 2, yb + h, "DIA_1")
    sp.add_circle((xf, yb + h / 2), min(w, h) / 2 - 1.2, dxfattribs={"layer": "DIA_1"})
    return w, h


def rele_formc(sp, x0, y0, nomes_bornes, escala=1.0, dx_comum=10.0, dx_contato=19.0, passo_b=3.4):
    """Relé Form-C: comum + NF ("fechado") + NA ("aberto") — convenção já usada pelos relés
    da central (TB4/TB5, ver `gerador.desenhar_central`), reaproveitada aqui em escala menor
    como equipamento conectado do módulo de relé (MR/FRM-1). `nomes_bornes` = (comum, nf, na)
    com os 3 nomes reais do contato (ex.: central ("C","NC","NO"); FRM-1 contato 1:
    ("T10","T9","T8")). `escala` reduz proporcionalmente afastamentos E altura de texto, junto
    (nunca só o espaço com o texto no tamanho original — line cortando texto certo quando os
    dois não encolhem iguais). Devolve (posições y de C/NC/NO, y final da régua, abaixo da
    última borne)."""
    xb_ = x0
    xp = x0 - dx_comum * escala
    xc = x0 - dx_contato * escala
    c_nome, nf_nome, na_nome = nomes_bornes
    ys = {}
    y = y0
    # nomes_bornes pode ter texto mais comprido que "C"/"NC"/"NO" (ex.: "T10") — folga maior
    # que o estritamente necessário pro caso original, de propósito.
    for nome, chave in ((c_nome, "C"), (nf_nome, "NC"), (na_nome, "NO")):
        SQ(sp, xb_, y, 1.4 * escala)
        T(sp, nome, xb_ - 4.5 * escala, y, H_PEQ * escala, TA.MIDDLE_RIGHT, "DIA_1")
        ys[chave] = y
        y -= passo_b * escala
    L(sp, (xp + 0.45 * escala, ys["C"]), (xb_ - 8.0 * escala, ys["C"]), "DIA_FIO-CP")
    sp.add_circle((xp, ys["C"]), 0.45 * escala, dxfattribs={"layer": "DIA_1"})
    for chave, txt in (("NC", "fechado"), ("NO", "aberto")):
        L(sp, (xc + 0.45 * escala, ys[chave]), (xb_ - 8.4 * escala, ys[chave]), "DIA_FIO-CP")
        sp.add_circle((xc, ys[chave]), 0.45 * escala, dxfattribs={"layer": "DIA_1"})
        T(sp, txt, xc - 1.0 * escala, ys[chave], 1.3 * escala, TA.MIDDLE_RIGHT, "DIA_1")
    L(sp, (xp - 0.35 * escala, ys["C"] - 0.25 * escala), (xc + 0.2 * escala, ys["NC"] + 0.45 * escala), "DIA_1")
    return ys, y


def simbolo_rele_equipamento(sp, xf, yb, bornes=("T10", "T9", "T8")):
    """Equipamento conectado do módulo de relé (MR/FRM-1): o mesmo relé Form-C de
    `rele_formc`, em escala compacta pra caber ao lado do dispositivo no laço. `bornes` = os
    3 nomes reais do contato usado (contato 1 do FRM-1: T10 C, T9 NF, T8 NA — ver
    `catalogo.BORNES_TXT["MR"]`). Devolve a altura total ocupada a partir de yb."""
    ys, y_fim = rele_formc(sp, xf + 6.0, yb + 6.5, bornes, escala=0.6)
    return ys["C"] - yb + 1.5


def dispositivo(sp, tipo, x, yc, tag, end, campo, fio, modelo=""):
    """desenha o dispositivo e o laço passando por ele; devolve (x_entrada, x_saida) dos condutores"""
    yp, yn = yc + DYW, yc - DYW
    if tipo == "ISO":
        d_isolador(sp, x, yc, tag)
        return x - 6.65, x + 6.65
    modelo_fio = tipo == "MM" and _modelo_fio(modelo)
    if tipo in ("DF", "DT"):
        (xp, ypt), (xn, ynt) = d_detector(sp, x, yc, tag, end)
    elif tipo == "AM":
        (xp, ypt), (xn, ynt) = d_caixa(sp, x, yc, tag, end, "2", "1")
    elif tipo == "AV":
        (xp, ypt), (xn, ynt) = d_avisador(sp, x, yc, tag, end or "P2RL")
    elif modelo_fio:
        (xp, ypt), (xn, ynt) = d_caixa_fios(sp, x, yc, tag, end, MODELOS_FIO[modelo_fio])
    else:
        (xp, ypt), (xn, ynt) = d_caixa(sp, x, yc, tag, end, "T2", "T1", w=14, campo=CAMPO_BORNES[tipo])
    # condutor + desce em V até o borne (+); condutor - sobe em V até o borne (-)
    PL(sp, [(xp - 2.6, yp), (xp, ypt + 0.65), (xp + 2.6, yp)], fio)
    PL(sp, [(xn - 2.6, yn), (xn, ynt - 0.65), (xn + 2.6, yn)], fio)
    # Posição das chaves rotativas DEZ/UNI não é mais desenhada aqui — fica só na lista de
    # endereços (gerador.desenhar_lista) e na legenda de simbologia, que explica a notação.
    if campo:
        # campo = (TAG, Descrição, modo) — modo decidido por Gerador.item() conforme o tipo
        # (e, pro MC, se ele já é origem de um circuito NAC modelado — ver item() e desenho
        # do próprio circuito em gerador.desenhar_nacs/bloco_modulo). Só desenhado quando TAG
        # ou Descrição do equipamento conectado estiverem preenchidos.
        cod, desc, modo = campo
        xf = x + 3.9                      # centro dos bornes de campo
        yb = yp + 5.0
        if modo == "rotulo":
            # MC que já está conectado pela fiação do próprio circuito NAC — só um rótulo
            # pequeno junto ao módulo, sem símbolo de carga (evita desenhar a ligação 2x).
            if cod:
                T(sp, cod, xf, yb + 1.0, H_DISP, TA.BOTTOM_CENTER, "DIA_TX1")
            if desc:
                T(sp, desc, xf, yb - 1.0, H_PEQ, TA.TOP_CENTER, "DIA_TX1")
        else:
            if modo == "contato":
                w, hb = simbolo_contato_na(sp, xf, yb)
            elif modo == "rele":
                hb = simbolo_rele_equipamento(sp, xf, yb, bornes=("T10", "T9", "T8"))
                w = 12
            else:  # "carga" — MC standalone (não é origem de nenhum circuito NAC modelado)
                w, hb = simbolo_carga_generica(sp, xf, yb, w=14)
            ytopo = yb + hb + 1.2
            if cod:
                T(sp, cod, xf, ytopo + (H_PEQ + 0.3 if desc else 0), H_DISP, TA.BOTTOM_CENTER, "DIA_TX1")
            if desc:
                T(sp, desc, xf, ytopo, H_PEQ, TA.BOTTOM_CENTER, "DIA_TX1")
            for xx, _ in CAMPO_BORNES[tipo]:
                L(sp, (x + xx, yc + 5.65), (x + xx, yb), "DIA_FIO-CP")
    return xp - 2.6, xp + 2.6


def faixa(sp, itens, x0, yc, fio, cont_ini, cont_fim, local, tag_cabo, texto_ini="", texto_fim="", elr=None):
    """um trecho de circuito: continuação, identificação do cabo, dispositivos com o par passando por eles,
    retângulo do local e continuação no fim (ou ELR). Devolve o x final."""
    yp, yn = yc + DYW, yc - DYW
    xw = continuacao(sp, x0, yc, cont_ini, "ini") if cont_ini is not None else x0
    xs = [x0 + 34 + i * PASSO for i in range(len(itens))]
    xend = xs[-1] + 14
    # condutores entre dispositivos
    cursor = xw
    for x, it in zip(xs, itens):
        a, b_ = dispositivo(sp, it[0], x, yc, it[2], it[1], it[4], fio, modelo=it[5] if len(it) > 5 else "")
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
    # local
    ytop = yp + 24
    PL(sp, [(x0 + 8, ybot), (xbox, ybot), (xbox, ytop), (x0 + 8, ytop)], "DIA_AREA", True)
    l1, l2 = local
    T(sp, l1, x0 + 9.5, ytop - 1.2, H_ROT * 0.9, TA.TOP_LEFT, "DIA_TX1")
    T(sp, l2, x0 + 9.5, ytop - 3.8, H_ROT * 0.9, TA.TOP_LEFT, "DIA_TX1")
    # textos de origem/destino abaixo do local
    if texto_ini:
        T(sp, texto_ini, x0 - 3.2, ybot - 1.5, H_DISP, TA.TOP_LEFT, "DIA_TX1")
    if texto_fim and not elr:
        T(sp, texto_fim, xend + 10, ybot - 1.5, H_DISP, TA.TOP_RIGHT, "DIA_TX1")
    return xend


def titulo_secao(sp, txt, x, y):
    T(sp, txt, x, y, 3.0, TA.LEFT, "DIA_TIT")
    L(sp, (x, y - 1.2), (x + len(txt) * 2.45, y - 1.2), "DIA_TIT")
