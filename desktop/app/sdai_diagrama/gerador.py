"""Gera o conjunto de folhas A3 (DXF + PDF) do diagrama trifilar de SDAI a partir dos dados de entrada."""
import os
import ezdxf
from ezdxf.addons import Importer
from ezdxf.enums import TextEntityAlignment as TA

from .catalogo import TIPOS, BORNES_TXT, CAMPO_BORNES, MODELOS_FIO, PERFIS, ELR_MODULO, chaves
from .desenho import (preparar_camadas, T, L, PL, R, SQ, DYW, PASSO, H_DISP, H_ROT, H_PEQ,
                      continuacao, id_cabo, elr_fim, d_detector, d_caixa, d_caixa_fios, d_isolador, d_avisador,
                      faixa, titulo_secao, rele_formc, simbolo_contato_na, simbolo_carga_generica,
                      simbolo_rele_equipamento)

AQUI = os.path.dirname(os.path.abspath(__file__))
CARIMBO = os.path.join(AQUI, "carimbo_prevent.dxf")

MAX_SLC_FAIXA = 12        # dispositivos por faixa do laço (largura útil do A3)
MAX_NAC_FAIXA = 11        # avisadores por faixa de NAC da central
MAX_NACR_FAIXA = 6        # avisadores na faixa ao lado do módulo de controle
Y_FAIXAS = (226, 124)     # duas faixas por folha de laço
LINHAS_LISTA = 34
LINHAS_CE, COLS_CE = 20, 8


class Gerador:
    def __init__(self, dados):
        self.d = dados
        self.proj = dados["projeto"]
        self.perfil = PERFIS[self.proj["tecnologia"]]
        self.doc = ezdxf.new("R2018", setup=True)
        self.doc.units = ezdxf.units.MM
        preparar_camadas(self.doc)
        src = ezdxf.readfile(CARIMBO)
        imp = Importer(src, self.doc)
        imp.import_blocks(["FORMATO A3 DIAG - PE-E-005", "REVISÕES MANABI"])
        imp.import_tables("styles")
        imp.finalize()
        self.rev_attribs = list(next(e for e in src.modelspace().query("INSERT")
                                     if e.dxf.name == "REVISÕES MANABI").attribs)
        self.folhas = []          # [(layout, título)]
        self.cont = 0             # numeração global dos pontos de continuação

    # ------------------------------------------------------------ utilidades
    def nova_folha(self, titulo):
        lay = self.doc.layouts.new(f"FL-{len(self.folhas) + 1:02d}")
        lay.page_setup(size=(420, 297), margins=(0, 0, 0, 0), units="mm")
        self.folhas.append((lay, titulo))
        return lay

    def prox_cont(self):
        self.cont += 1
        return self.cont

    def local2(self, cod):
        loc = self.d["locais"].get(cod)
        return (loc["linha1"], loc["linha2"]) if loc else (cod, "")

    def local_txt(self, cod):
        a, b = self.local2(cod)
        return f"{a} - {b}" if b else a

    # ------------------------------------------------------------ carimbo PREVENT
    def carimbo(self, sp, titulo, num, total):
        p = self.proj
        sp.add_blockref("FORMATO A3 DIAG - PE-E-005", (0, 0), dxfattribs={"xscale": 10, "yscale": 10, "layer": "FORMATO"})
        rv = sp.add_blockref("REVISÕES MANABI", (154.333332937967, 28.49993070702053), dxfattribs={"layer": "_TEXTO"})
        vals = []
        for i in range(5):
            r = p["revisoes"][i] if i < len(p["revisoes"]) else (str(i), "", "", "", "", "", "", "")
            vals += [str(v) for v in r]
        for a, v in zip(self.rev_attribs, vals):
            at = rv.add_attrib(a.dxf.tag, v, insert=tuple(c * 10 for c in a.dxf.insert))
            at.dxf.height = a.dxf.height * 10
            at.dxf.style = a.dxf.style
            at.dxf.width = a.dxf.get("width", 1)
            if a.dxf.get("halign", 0) or a.dxf.get("valign", 0):
                at.dxf.halign = a.dxf.halign
                at.dxf.valign = a.dxf.get("valign", 0)
                at.dxf.align_point = tuple(c * 10 for c in a.dxf.align_point)

        def campo(txt, x, y, h, anexo=2):
            sp.add_mtext(str(txt), dxfattribs={"char_height": h * 10, "style": "PREVENT", "layer": "_TEXTO",
                                               "attachment_point": anexo}).set_location((x * 10, y * 10))
        campo(p["cliente"], 26.3, 5.1, 0.35, 5)
        for txt, (x, y, h) in [(p["obra"][0], (29.262, 5.137, 0.21)), (p["obra"][1], (29.262, 4.707, 0.25)),
                               (p["obra"][2], (29.262, 4.277, 0.25)), (p["titulo1"], (23.801, 3.432, 0.26)),
                               (p["titulo2"], (23.801, 2.642, 0.26)), (titulo.upper(), (23.801, 1.798, 0.25)),
                               (f"CENTRAL {p['tag_painel']} – {self.perfil['nome']}", (23.801, 1.038, 0.22))]:
            sp.add_text(str(txt), dxfattribs={"height": h * 10, "style": "PREVENT", "layer": "_TEXTO",
                                              "insert": (x * 10, y * 10)})
        campo(p["num_tipo"], 36.27, 3.412, 0.25)
        campo(p["num_discip"], 36.87, 3.411, 0.25)
        campo(p["num_projeto"], 38.497, 3.411, 0.25)
        campo(p["num_seq"], 40.231, 3.411, 0.25)
        campo(f"R{p['rev']}", 40.954, 3.411, 0.25)
        campo(p["projetista"], 38.65, 2.214, 0.25)
        campo(p["escala"], 37.05, 1.14, 0.25)
        campo(f"{num:02d}/{total:02d}", 38.9, 1.115, 0.25)
        campo(p["rev"], 40.5, 1.117, 0.25)

    # ------------------------------------------------------------ planejamento do laço SLC
    def planejar_lacos(self):
        """divide cada laço em faixas: grupos consecutivos do mesmo local, no máximo MAX_SLC_FAIXA por faixa"""
        lacos = {}
        for dv in sorted(self.d["slc"], key=lambda r: (r["laco"], r["seq"])):
            lacos.setdefault(dv["laco"], []).append(dv)
        plano = {}
        for laco, devs in lacos.items():
            faixas = []
            for dv in devs:
                if faixas and faixas[-1]["local"] == dv["local"] and len(faixas[-1]["itens"]) < MAX_SLC_FAIXA:
                    faixas[-1]["itens"].append(dv)
                else:
                    continua_local = bool(faixas) and faixas[-1]["local"] == dv["local"]
                    faixas.append({"local": dv["local"], "itens": [dv], "continua_local": continua_local})
            plano[laco] = faixas
        return plano

    def item(self, dv):
        """Monta a tupla (tipo, endereço/modelo, tag, local, campo, modelo) que `desenho.faixa`
        passa pra `dispositivo()`. `campo` só existe (TAG, Descrição, modo) quando o
        equipamento conectado (colunas TAG/Descrição do dispositivo) tem algo preenchido —
        "modo" decide qual símbolo desenhar (ver desenho.simbolo_* e §4 do CLAUDE.md):
        - MM: "contato" (contato NA + ELR, sempre).
        - MR: "rele" (contato reversível Form-C, sempre).
        - MC: "rotulo" se ele já é origem de um circuito NAC modelado (a fiação real já é
          desenhada em desenhar_nacs/bloco_modulo — aqui só um rótulo, sem símbolo de carga,
          pra não desenhar a ligação duas vezes); "carga" (carga genérica em T6/T7) se não."""
        cod, desc = dv.get("campo_cod", ""), dv.get("campo_desc", "")
        campo = None
        if cod or desc:
            if dv["tipo"] == "MM":
                modo = "contato"
            elif dv["tipo"] == "MR":
                modo = "rele"
            elif dv["tipo"] == "MC":
                eh_origem_nac = any(c["origem_tipo"] == "MODULO" and c.get("origem_tag") == dv["tag"]
                                     for c in self.d["circuitos"])
                modo = "rotulo" if eh_origem_nac else "carga"
            else:
                modo = None
            campo = (cod, desc, modo)
        return (dv["tipo"], dv["end"], dv["tag"], dv["local"], campo, dv.get("modelo", ""))

    # ------------------------------------------------------------ geração
    def gerar(self, pasta, nome):
        f_capa = self.nova_folha("Capa")
        f_ind = self.nova_folha("Índice de folhas")
        f_simb = self.nova_folha("Simbologia e notas gerais")
        f_cen = self.nova_folha(f"Central {self.proj['tecnologia']} - bornes e saídas")

        plano = self.planejar_lacos()
        nacs_central = [c for c in self.d["circuitos"] if c["origem_tipo"] == "CENTRAL"]
        nacs_modulo = [c for c in self.d["circuitos"] if c["origem_tipo"] == "MODULO"]

        # numeração de continuação na ordem da central: saída do laço, retorno, NACs, 24 V
        cont_slc = {}
        for laco, faixas in plano.items():
            ini = self.prox_cont()
            meios = [self.prox_cont() for _ in range(len(faixas) - 1)]
            ret = self.prox_cont()
            cont_slc[laco] = [ini] + meios + [ret]
        cont_nac = {c["circuito"]: self.prox_cont() for c in nacs_central}
        cont_24 = [self.prox_cont() for _ in nacs_modulo]
        self.cont_24_primeiro = cont_24[0] if cont_24 else None

        self.desenhar_capa(f_capa)
        self.desenhar_simbologia(f_simb)
        self.desenhar_central(f_cen, cont_slc, cont_nac, cont_24, nacs_central)
        for laco, faixas in plano.items():
            self.desenhar_laco(laco, faixas, cont_slc[laco])
        self.desenhar_nacs(nacs_central, nacs_modulo, cont_nac, cont_24)
        self.desenhar_lista()
        self.desenhar_ce()
        self.desenhar_indice(f_ind)
        total = len(self.folhas)
        for i, (lay, tit) in enumerate(self.folhas, 1):
            self.carimbo(lay, tit, i, total)
        self.doc.layouts.delete("Layout1")
        os.makedirs(pasta, exist_ok=True)
        dxf = os.path.join(pasta, nome + ".dxf")
        self.doc.saveas(dxf)
        return dxf

    # ------------------------------------------------------------ folhas
    def desenhar_capa(self, sp):
        p = self.proj
        T(sp, p["titulo1"], 215, 205, 7, TA.MIDDLE_CENTER)
        T(sp, p["titulo2"], 215, 190, 5.5, TA.MIDDLE_CENTER)
        T(sp, p["obra"][0], 215, 170, 3.5, TA.MIDDLE_CENTER)
        T(sp, f"Cliente: {p['cliente']}", 215, 158, 3.5, TA.MIDDLE_CENTER)
        T(sp, f"Central: {p['tag_painel']} – {self.perfil['nome']}  |  Documento {p['documento']}  |  Rev. {p['rev']}",
          215, 146, 3.0, TA.MIDDLE_CENTER)

    def desenhar_indice(self, sp):
        p = self.proj
        titulo_secao(sp, "ÍNDICE DE FOLHAS", 40, 268)
        xi, yi, hi = 40, 256, 6.4
        cols = [(0, "Folha"), (25, "Título da folha"), (165, "Documento"), (245, "Rev.")]
        larg, total = 265, len(self.folhas)
        nl = total + 1
        R(sp, xi, yi - hi * nl, xi + larg, yi, "SDAI-TABELA")
        for k in range(1, nl):
            L(sp, (xi, yi - hi * k), (xi + larg, yi - hi * k), "SDAI-TABELA")
        for dx, _ in cols[1:]:
            L(sp, (xi + dx, yi), (xi + dx, yi - hi * nl), "SDAI-TABELA")
        for dx, nome in cols:
            T(sp, nome, xi + dx + 2, yi - hi / 2, 2.4, TA.MIDDLE_LEFT)
        for i, (_, tit) in enumerate(self.folhas):
            yc = yi - hi * (i + 1) - hi / 2
            for dx, v in zip([0, 25, 165, 245], [f"{i + 1:02d}/{total:02d}", tit, p["documento"], p["rev"]]):
                T(sp, v, xi + dx + 2, yc, 2.3, TA.MIDDLE_LEFT)

    def desenhar_simbologia(self, sp):
        titulo_secao(sp, "SIMBOLOGIA", 32, 272)
        y = 256
        amostras = [
            ("DF", lambda x, yy: d_detector(sp, x, yy, "DF-01", "1D001")),
            ("DT", lambda x, yy: d_detector(sp, x, yy, "DT-01", "1D002")),
            ("AM", lambda x, yy: d_caixa(sp, x, yy, "AM-01", "1M001", "2", "1")),
            ("MM", lambda x, yy: d_caixa(sp, x, yy, "MM-01", "1M011", "T2", "T1", w=14, campo=CAMPO_BORNES["MM"])),
            ("MC", lambda x, yy: d_caixa(sp, x, yy, "MC-01", "1M012", "T2", "T1", w=14, campo=CAMPO_BORNES["MC"])),
            ("MR", lambda x, yy: d_caixa(sp, x, yy, "MR-01", "1M013", "T2", "T1", w=14, campo=CAMPO_BORNES["MR"])),
            ("AV", lambda x, yy: d_avisador(sp, x, yy, "AV-01")),
        ]
        for tipo, fn in amostras:
            fn(42, y)
            T(sp, TIPOS[tipo][0], 58, y + 2.2, 2.2, TA.MIDDLE_LEFT, "SDAI-TEXTO")
            T(sp, f"Modelo: {TIPOS[tipo][1]}", 58, y - 1.0, 1.7, TA.MIDDLE_LEFT, "DIA_1")
            T(sp, BORNES_TXT[tipo], 58, y - 3.8, 1.5, TA.MIDDLE_LEFT, "DIA_1")
            y -= 17.5
        d_isolador(sp, 42, y - 3, "ISO-01")
        T(sp, TIPOS["ISO"][0], 58, y - 1.0, 2.2, TA.MIDDLE_LEFT, "SDAI-TEXTO")
        T(sp, f"Modelo: {TIPOS['ISO'][1]}", 58, y - 4.2, 1.7, TA.MIDDLE_LEFT, "DIA_1")
        T(sp, BORNES_TXT["ISO"], 58, y - 7.0, 1.5, TA.MIDDLE_LEFT, "DIA_1")

        # equipamento conectado (só desenhado quando TAG ou Descrição do dispositivo estão
        # preenchidas — ver Gerador.item/desenho.dispositivo) e FMM-101 (fiação por rabichos,
        # não por borne) — símbolos provisórios, trocar pela NBR 17240 Anexo A quando chegar.
        # Duas colunas (não cabe em 1 só, de cima a baixo, sem passar da área útil).
        T(sp, "Equipamento conectado (TAG/Descrição preenchidas) e FMM-101:", 32, 115, 2.0, TA.LEFT, "DIA_TX1")
        amostras2 = [
            (42, 103, "Monitoração (MM): contato NA + ELR", lambda x, yy: simbolo_contato_na(sp, x, yy - 4)),
            (140, 103, "Controle (MC) standalone: carga (T6/T7)", lambda x, yy: simbolo_carga_generica(sp, x, yy - 4)),
            (42, 81, "Relé (MR): contato reversível", lambda x, yy: simbolo_rele_equipamento(sp, x, yy - 5)),
            (140, 81, "FMM-101: fiação por rabichos (sem borne)",
             lambda x, yy: d_caixa_fios(sp, x, yy, "MM-01", "1M011", MODELOS_FIO["FMM-101"])),
        ]
        for xs, ys, desc, fn in amostras2:
            fn(xs, ys)
            T(sp, desc, xs + 16, ys, 1.8, TA.MIDDLE_LEFT, "SDAI-TEXTO")

        titulo_secao(sp, "CONDUTORES E MARCAÇÕES", 232, 272)
        y = 258
        for lay, desc in [("DIA_FIO-LI", "Laço SLC (CAD: ciano)"), ("DIA_FIO-NAC", "Circuito NAC de avisadores (CAD: verde)"),
                          ("DIA_FIO-AL", "Alimentação 24 Vcc (CAD: magenta)"),
                          ("DIA_FIO-CP", "Ligação a equipamento de campo (CAD: vermelho)")]:
            L(sp, (232, y + 1.5), (256, y + 1.5), lay)
            L(sp, (232, y - 1.5), (256, y - 1.5), lay)
            T(sp, desc, 262, y, 2.0, TA.MIDDLE_LEFT)
            y -= 9
        T(sp, "VM", 244, y + 2.2, H_DISP, TA.BOTTOM_CENTER, "DIA_1")
        L(sp, (232, y + 1.5), (256, y + 1.5), "DIA_FIO-LI")
        L(sp, (232, y - 1.5), (256, y - 1.5), "DIA_FIO-LI")
        T(sp, "PT", 244, y - 2.2, H_DISP, TA.TOP_CENTER, "DIA_1")
        T(sp, "Condutor + (vermelho, VM) e - (preto, PT)", 262, y, 2.0, TA.MIDDLE_LEFT)
        y -= 14
        id_cabo(sp, 244, y, "L1", dy=2.5)
        L(sp, (234, y + 2.5), (254, y + 2.5), "DIA_FIO-LI")
        L(sp, (234, y - 2.5), (254, y - 2.5), "DIA_FIO-LI")
        T(sp, "Identificação do cabo (L1 = laço 1, L1r = retorno)", 262, y, 2.0, TA.MIDDLE_LEFT)
        y -= 14
        continuacao(sp, 238, y, 1, "ini", dy=2.5)
        L(sp, (242.5, y + 2.5), (256, y + 2.5), "DIA_FIO-LI")
        L(sp, (242.5, y - 2.5), (256, y - 2.5), "DIA_FIO-LI")
        T(sp, "Continuação do circuito (mesmo número na outra ponta)", 262, y, 2.0, TA.MIDDLE_LEFT)
        y -= 12
        PL(sp, [(232, y - 3), (256, y - 3), (256, y + 3), (232, y + 3)], "DIA_AREA", True)
        T(sp, "Local de instalação", 262, y, 2.0, TA.MIDDLE_LEFT)
        y -= 11
        L(sp, (244, y + 4), (244, y + 2), "DIA_FIO-NAC")
        R(sp, 243, y - 2, 245, y + 2, "DIA_1")
        L(sp, (244, y - 2), (244, y - 4), "DIA_FIO-NAC")
        T(sp, "Resistor de fim de linha (ELR)", 262, y, 2.0, TA.MIDDLE_LEFT)
        y -= 9
        T(sp, "DEZ 1  UNI 1", 244, y, H_PEQ, TA.MIDDLE_CENTER, "DIA_1")
        T(sp, "Posição das chaves rotativas de endereço", 262, y, 2.0, TA.MIDDLE_LEFT)

        titulo_secao(sp, "NOTAS GERAIS", 232, 150)
        pf = self.perfil
        notas = [
            "1. Laço SLC classe A: sai nos bornes de saída e retorna nos bornes",
            "   de retorno da central. Sem derivação em T.",
            f"2. NACs da central em classe B, {pf['elr_nac']} no último avisador.",
            f"3. NAC de módulo de controle (FCM-1) em classe B, {ELR_MODULO}.",
            "4. Endereço nas chaves rotativas DEZ/UNI (fábrica: 00).",
            "   LDnnn = detector, LMnnn = módulo (L = número do laço).",
            "5. Isoladores ISO-X em série, no início de cada local.",
            "6. Módulos de controle alimentados pela saída 24 Vcc da central;",
            "   supervisão por código de tipo FlashScan (manual SLC, A.2.1).",
            f"7. {pf['limite_corrente']}",
            f"8. Bornes conforme manuais {pf['manuais']}.",
            "9. Conferir bornes e compatibilidade dos modelos indicados.",
        ]
        for i, n in enumerate(notas):
            T(sp, n, 232, 141 - 5.2 * i, 1.9, TA.LEFT, "TEXTO3")

    def desenhar_central(self, sp, cont_slc, cont_nac, cont_24, nacs_central):
        pf = self.perfil
        titulo_secao(sp, "CENTRAL DE ALARME - BORNES E SAÍDAS", 32, 276)
        R(sp, 55, 66, 165, 262, "DIA_1")
        T(sp, "CENTRAL DE ALARME DE INCÊNDIO", 110, 255, 2.6, TA.MIDDLE_CENTER, "DIA_1")
        T(sp, pf["nome"], 110, 250, 2.6, TA.MIDDLE_CENTER, "DIA_1")
        T(sp, f"Tag do painel: {self.proj['tag_painel']}", 110, 245, 2.2, TA.MIDDLE_CENTER, "DIA_1")
        nac_por_num = {c["origem_num"]: c for c in nacs_central}
        saidas = []
        for s in pf["slc"]:
            if s["laco"] in cont_slc:
                c = cont_slc[s["laco"]]
                saidas.append((s["saida"][0], s["saida"][1], "DIA_FIO-LI", f"L{s['laco']}", c[0],
                               f"segue p/ laço {s['laco']} (início)"))
                saidas.append((s["retorno"][0], s["retorno"][1], "DIA_FIO-LI", f"L{s['laco']}r", c[-1],
                               f"vem do laço {s['laco']} (retorno classe A)"))
        for num, borne, pinos in pf["nacs"]:
            c = nac_por_num.get(num)
            if c:
                saidas.append((borne, pinos, "DIA_FIO-NAC", c["circuito"], cont_nac[c["circuito"]],
                               f"segue p/ {c['circuito']} ({self.local_txt(c['local'])})"))
            else:
                saidas.append((borne, pinos, "DIA_FIO-NAC", None, None, f"Reserva: {pf['elr_nac']} entre B+ e B-"))
        if cont_24:
            saidas.append((pf["aux24"][0], pf["aux24"][1], "DIA_FIO-AL", "24A", cont_24[0],
                           "segue p/ alimentação dos módulos de controle"))
        n = len(saidas)
        passo = min(22.0, (242 - 134) / max(n - 1, 1))
        for k, (nome, pinos, fio, cabo, num, dest) in enumerate(saidas):
            y = 242 - k * passo
            T(sp, nome, 152, y, 2.0, TA.MIDDLE_RIGHT, "DIA_1")
            for dy, pol in zip((2.5, -2.5), pinos):
                SQ(sp, 165, y + dy, 1.4)
                T(sp, pol, 163.4, y + dy, H_PEQ, TA.MIDDLE_RIGHT, "DIA_1")
                if cabo:
                    L(sp, (165.7, y + dy), (262, y + dy), fio)
            if cabo:
                id_cabo(sp, 190, y, cabo, dy=2.5)
                continuacao(sp, 266.5, y, num, "fim", dy=2.5)
                T(sp, dest, 272, y, 2.0, TA.MIDDLE_LEFT, "DIA_TX1")
            else:
                T(sp, dest, 170, y, 1.8, TA.MIDDLE_LEFT, "DIA_TX1")
        # relés Form-C: contatos dentro da central, régua de bornes na borda (rele_formc —
        # mesma convenção reaproveitada em escala menor pro equipamento conectado do MR/FRM-1)
        y = 118.0
        folga_g = 2.6
        tb_ant = None
        for tb, rele in pf["reles"]:
            if tb_ant and tb != tb_ant:
                ym_ = y + (3.4 + folga_g) / 2
                L(sp, (118, ym_), (159, ym_), "DIA_1")
            tb_ant = tb
            ys, y = rele_formc(sp, 165.0, y, ("C", "NC", "NO"))
            T(sp, tb, 128, ys["C"] - 0.4, 2.0, TA.MIDDLE_CENTER, "DIA_1")
            T(sp, rele, 128, ys["NC"] - 1.2, 1.6, TA.MIDDLE_CENTER, "DIA_1")
            y -= folga_g
        for k, txt in enumerate(pf["rele_txt"] + ["Contatos em repouso.", "Reserva p/ supervisório."]):
            T(sp, txt, 60, 88 - 3 * k, 1.7, TA.LEFT, "DIA_TX1")
        # alimentação e baterias
        tb1, tb3 = pf["alimentacao"]
        for k, nm in enumerate(["F", "N", "T"]):
            L(sp, (34, 236 - 3.5 * k), (55, 236 - 3.5 * k), "DIA_FIO-AL")
            T(sp, nm, 35, 236.5 - 3.5 * k, H_PEQ, TA.BOTTOM_LEFT, "DIA_1")
        T(sp, "220 Vca", 34, 244, 1.8, TA.LEFT, "DIA_TX1")
        T(sp, tb1, 34, 240.5, 1.4, TA.LEFT, "DIA_TX1")
        T(sp, "circ. exclusivo", 34, 224, 1.4, TA.LEFT, "DIA_TX1")
        R(sp, 34, 150, 51, 168, "DIA_1")
        T(sp, "BATERIA", 42.5, 161, 1.6, TA.MIDDLE_CENTER, "DIA_1")
        T(sp, "2 x 12 V", 42.5, 157, 1.6, TA.MIDDLE_CENTER, "DIA_1")
        L(sp, (51, 159), (55, 159), "DIA_FIO-AL")
        T(sp, tb3, 34, 170, 1.4, TA.LEFT, "DIA_TX1")
        for k, t in enumerate(["Capacidade", "conf. cálculo", "de autonomia"]):
            T(sp, t, 34, 146 - 2.5 * k, 1.4, TA.LEFT, "DIA_TX1")
        # chaves e jumpers
        usados = {c["origem_num"] for c in nacs_central}
        cj = []
        for nome, func in pf["chaves"]:
            if "backup NAC#" in func:
                n_ = int(func.split("#")[1])
                cj.append((nome, func, "LIGADA" if n_ in usados else "DESLIGADA (reserva)"))
            elif "Detecção" in func:
                cj.append((nome, func, "ATIVADA"))
            else:
                cj.append((nome, func, "Conferir no manual"))
        cj.append(("Programação", "SLC estilo 6; NACs estilo Y", "VeriFire Tools"))
        T(sp, "CHAVES E JUMPERS A CONFIGURAR NA CENTRAL", 240, 104, 2.2, TA.LEFT, "DIA_TX1")
        xt, yt, ht = 240, 101, 4.2
        R(sp, xt, yt - ht * len(cj), xt + 170, yt, "SDAI-TABELA")
        for k, (a, b_, c) in enumerate(cj):
            yy = yt - ht * (k + 1)
            if k:
                L(sp, (xt, yy + ht), (xt + 170, yy + ht), "SDAI-TABELA")
            T(sp, a, xt + 1.5, yy + ht / 2, 1.8, TA.MIDDLE_LEFT)
            T(sp, b_, xt + 26, yy + ht / 2, 1.8, TA.MIDDLE_LEFT)
            T(sp, c, xt + 108, yy + ht / 2, 1.8, TA.MIDDLE_LEFT)
        L(sp, (xt + 24, yt), (xt + 24, yt - ht * len(cj)), "SDAI-TABELA")
        L(sp, (xt + 106, yt), (xt + 106, yt - ht * len(cj)), "SDAI-TABELA")
        T(sp, "Não ligar o alarme backup em NAC usado para descarga de agente.", 240, yt - ht * len(cj) - 3.5,
          1.6, TA.LEFT, "TEXTO3")

    def desenhar_laco(self, laco, faixas, conts):
        n_tot = len(faixas)
        for k0 in range(0, n_tot, 2):
            par = faixas[k0:k0 + 2]
            locais_tit = ", ".join(dict.fromkeys(self.local2(f["local"])[0].title() for f in par))
            sp = self.nova_folha(f"Laço SLC {laco} - {locais_tit}")
            for j, fx in enumerate(par):
                k = k0 + j
                yc = Y_FAIXAS[j]
                titulo_secao(sp, f"LAÇO SLC {laco} - CLASSE A - TRECHO {k + 1} DE {n_tot}", 32, yc + 50)
                l1, l2 = self.local2(fx["local"])
                local = (l1, l2 + (" (continuação)" if fx["continua_local"] else ""))
                txt_ini = f"vem da {self.proj['tag_painel']} (saída do laço)" if k == 0 else "vem do trecho anterior"
                txt_fim = f"retorno à {self.proj['tag_painel']} (classe A)" if k == n_tot - 1 else "segue no próximo trecho"
                faixa(sp, [self.item(dv) for dv in fx["itens"]], 36, yc, "DIA_FIO-LI", conts[k], conts[k + 1],
                      local, f"L{laco}", txt_ini, txt_fim)
            if k0 + 2 >= n_tot:
                ndet = sum(1 for d in self.d["slc"] if d["laco"] == laco and TIPOS[d["tipo"]][2] is True)
                nmod = sum(1 for d in self.d["slc"] if d["laco"] == laco and TIPOS[d["tipo"]][2] is False)
                niso = sum(1 for d in self.d["slc"] if d["laco"] == laco and d["tipo"] == "ISO")
                y_txt = 76 if len(par) == 2 else 176
                T(sp, f"Retorno classe A: após o último dispositivo o cabo volta à central (cabo L{laco}r).",
                  40, y_txt, 2.0, TA.LEFT, "TEXTO3")
                T(sp, f"Total no laço {laco}: {ndet} detectores, {nmod} módulos (limite: "
                      f"{self.perfil['det_por_laco']} + {self.perfil['mod_por_laco']}), {niso} isoladores.",
                  40, y_txt - 6, 2.0, TA.LEFT, "TEXTO3")

    def desenhar_nacs(self, nacs_central, nacs_modulo, cont_nac, cont_24):
        pf = self.perfil
        avs = self.d["avisadores"]
        blocos = []   # cada bloco ocupa ~56 mm de altura: ("central", circ, itens, cont, ultimo) / ("modulo", ...)
        for c in nacs_central:
            itens = [("AV", a["modelo"], a["tag"], a["local"], None) for a in avs if a["circuito"] == c["circuito"]]
            partes = [itens[i:i + MAX_NAC_FAIXA] for i in range(0, len(itens), MAX_NAC_FAIXA)] or [[]]
            conts = [cont_nac[c["circuito"]]] + [self.prox_cont() for _ in partes[1:]]
            for i, pt in enumerate(partes):
                blocos.append(("central", c, pt, conts[i], conts[i + 1] if i + 1 < len(partes) else None, i))
        for k, c in enumerate(nacs_modulo):
            itens = [("AV", a["modelo"], a["tag"], a["local"], None) for a in avs if a["circuito"] == c["circuito"]]
            primeiro = itens[:MAX_NACR_FAIXA]
            resto = [itens[i:i + MAX_NAC_FAIXA] for i in range(MAX_NACR_FAIXA, len(itens), MAX_NAC_FAIXA)]
            prox24 = cont_24[k + 1] if k + 1 < len(cont_24) else None
            cont_r = self.prox_cont() if resto else None
            blocos.append(("modulo", c, primeiro, cont_24[k], prox24, cont_r))
            conts = [cont_r] + [self.prox_cont() for _ in resto[1:]]
            for i, pt in enumerate(resto):
                blocos.append(("central", c, pt, conts[i], conts[i + 1] if i + 1 < len(resto) else None, 1))
        for b0 in range(0, len(blocos), 3):
            sp = self.nova_folha("Circuitos NAC e alimentação 24 Vcc")
            for j, bl in enumerate(blocos[b0:b0 + 3]):
                ytit = 276 - 62 * j
                if bl[0] == "central":
                    _, c, itens, ci, cf, parte = bl
                    titulo_secao(sp, f"{c['circuito']} - CLASSE B - {self.local_txt(c['local'])}"
                                 + (" (continuação)" if parte else ""), 32, ytit)
                    if c["origem_tipo"] == "CENTRAL":
                        borne = next(b for n, b, _ in pf["nacs"] if n == c["origem_num"])
                        txt = f"vem da {self.proj['tag_painel']} {borne}" if not parte else "vem do trecho anterior"
                    else:
                        txt = f"vem do {c['origem_tag']}" if not parte else "vem do trecho anterior"
                    elr = c["elr"] if cf is None else None
                    faixa(sp, itens, 36, ytit - 36, "DIA_FIO-NAC", ci, cf, self.local2(c["local"]), c["circuito"],
                          txt, "segue no próximo trecho", elr=elr)
                else:
                    self.bloco_modulo(sp, bl, ytit)

    def bloco_modulo(self, sp, bl, ytit):
        _, c, itens, c24, prox24, cont_r = bl
        pf = self.perfil
        mod = next(d for d in self.d["slc"] if d["tag"] == c["origem_tag"])
        titulo_secao(sp, f"ALIMENTAÇÃO 24 Vcc E CIRCUITO {c['circuito']} - {mod['tag']} - {self.local_txt(c['local'])}",
                     32, ytit)
        ycr = ytit - 38
        yc24 = ycr + 16
        L(sp, (40.5, yc24 + 2.5), (150, yc24 + 2.5), "DIA_FIO-AL")
        L(sp, (40.5, yc24 - 2.5), (150, yc24 - 2.5), "DIA_FIO-AL")
        continuacao(sp, 36, yc24, c24, "ini", dy=2.5)
        id_cabo(sp, 52, yc24, "24A", dy=2.5)
        T(sp, f"vem da {self.proj['tag_painel']} {pf['aux24'][0]}" if c24 == self.cont_24_primeiro else "vem do módulo anterior",
          32.8, yc24 - 6.5, H_DISP, TA.TOP_LEFT, "DIA_TX1")
        R(sp, 150, ycr - 14, 178, yc24 + 6, "DIA_1")
        for (yy, nome) in [(yc24 + 2.5, "T10 (+)"), (yc24 - 2.5, "T11 (-)")]:
            SQ(sp, 150, yy)
            T(sp, nome, 151.6, yy, H_PEQ, TA.MIDDLE_LEFT, "DIA_1")
        for (yy, nome) in [(ycr + DYW, "T6 (+)"), (ycr - DYW, "T7 (-)")]:
            SQ(sp, 178, yy)
            T(sp, nome, 176.4, yy, H_PEQ, TA.MIDDLE_RIGHT, "DIA_1")
        T(sp, mod["tag"], 164, ycr + 2.5, H_ROT, TA.MIDDLE_CENTER, "DIA_1")
        T(sp, mod.get("modelo") or TIPOS["MC"][1], 164, ycr - 0.8, H_DISP, TA.MIDDLE_CENTER, "DIA_1")
        T(sp, mod["end"], 164, ycr - 3.8, H_DISP, TA.MIDDLE_CENTER, "DIA_1")
        if prox24:
            # derivação do 24 Vcc para o próximo módulo de controle (mesmos bornes T10/T11)
            yv1, yv2 = yc24 + 11.0, yc24 + 8.0
            L(sp, (118, yc24 + 2.5), (118, yv1), "DIA_FIO-AL")
            L(sp, (122, yc24 - 2.5), (122, yv2), "DIA_FIO-AL")
            for xx, yy in ((118, yc24 + 2.5), (122, yc24 - 2.5)):
                sp.add_circle((xx, yy), 0.5, dxfattribs={"layer": "DIA_FIO-AL"})
            L(sp, (118, yv1), (136, yv1), "DIA_FIO-AL")
            L(sp, (122, yv2), (136, yv2), "DIA_FIO-AL")
            continuacao(sp, 140.5, (yv1 + yv2) / 2, prox24, "fim", dy=1.5)
            T(sp, "segue p/ próximo módulo", 118, yv1 + 3.0, H_DISP, TA.BOTTOM_LEFT, "DIA_TX1")
        else:
            T(sp, pf["supervisao_24v"][:62], 60, yc24 + 9.5, 1.6, TA.LEFT, "TEXTO3")
            T(sp, pf["supervisao_24v"][62:], 60, yc24 + 6.8, 1.6, TA.LEFT, "TEXTO3")
        elr = c["elr"] if cont_r is None else None
        if itens:
            faixa(sp, itens, 178.65, ycr, "DIA_FIO-NAC", None, cont_r, self.local2(c["local"]), c["circuito"],
                  texto_fim="segue no próximo trecho", elr=elr)

    def desenhar_lista(self):
        pf = self.perfil
        linhas = [d for d in self.d["slc"] if d["tipo"] != "ISO"] + [d for d in self.d["slc"] if d["tipo"] == "ISO"]
        avs = self.d["avisadores"]
        n = max(len(linhas), len(avs))
        for k0 in range(0, max(n, 1), LINHAS_LISTA):
            sp = self.nova_folha("Lista de endereços")
            titulo_secao(sp, "LISTA DE ENDEREÇOS - LAÇOS SLC", 30, 276)
            cols = [(0, "Endereço"), (18, "Tag"), (35, "Tipo"), (88, "Modelo"), (112, "Local"), (150, "Chaves DEZ/UNI"),
                    (190, "Laço")]
            x0, y0, h = 30, 266, 5.2
            pag = linhas[k0:k0 + LINHAS_LISTA]
            if pag:
                R(sp, x0, y0 - h * (len(pag) + 1), x0 + 205, y0, "SDAI-TABELA")
                for dx, nome in cols:
                    T(sp, nome, x0 + dx + 1.5, y0 - h / 2, 2.2, TA.MIDDLE_LEFT)
                    if dx:
                        L(sp, (x0 + dx, y0), (x0 + dx, y0 - h * (len(pag) + 1)), "SDAI-TABELA")
                for i, d in enumerate(pag):
                    yy = y0 - h * (i + 1)
                    L(sp, (x0, yy), (x0 + 205, yy), "SDAI-TABELA")
                    modelo = (d.get("modelo") or TIPOS[d["tipo"]][1]).split(" + ")[0]
                    for dx, v in zip([0, 18, 35, 88, 112, 150, 190],
                                     [d["end"], d["tag"], TIPOS[d["tipo"]][0], modelo, self.local2(d["local"])[1].title()[:22],
                                      chaves(d["end"]) or "-", str(d["laco"])]):
                        T(sp, v, x0 + dx + 1.5, yy - h / 2, 2.0, TA.MIDDLE_LEFT)
            pa = avs[k0:k0 + LINHAS_LISTA]
            if pa:
                T(sp, "AVISADORES", 250, 266 + 3, 2.4, TA.LEFT, "DIA_TX1")
                xa = 250
                cols_a = [(0, "Tag"), (22, "Circuito"), (45, "Modelo"), (68, "Local")]
                R(sp, xa, y0 - h * (len(pa) + 1), xa + 120, y0, "SDAI-TABELA")
                for dx, nome in cols_a:
                    T(sp, nome, xa + dx + 1.5, y0 - h / 2, 2.2, TA.MIDDLE_LEFT)
                    if dx:
                        L(sp, (xa + dx, y0), (xa + dx, y0 - h * (len(pa) + 1)), "SDAI-TABELA")
                for i, a in enumerate(pa):
                    yy = y0 - h * (i + 1)
                    L(sp, (xa, yy), (xa + 120, yy), "SDAI-TABELA")
                    for dx, v in zip([0, 22, 45, 68], [a["tag"], a["circuito"], a["modelo"],
                                                       self.local2(a["local"])[1].title()[:24]]):
                        T(sp, v, xa + dx + 1.5, yy - h / 2, 2.0, TA.MIDDLE_LEFT)

    def desenhar_ce(self):
        ce = self.d["ce"]
        ent, sai, marc = ce["entradas"], ce["saidas"], ce["marcas"]
        if not ent or not sai:
            return
        for r0 in range(0, len(ent), LINHAS_CE):
            for c0 in range(0, len(sai), COLS_CE):
                sp = self.nova_folha("Matriz de causa e efeito")
                titulo_secao(sp, "MATRIZ DE CAUSA E EFEITO", 30, 276)
                x0, y0 = 30, 266
                wc, wo, hh, h = 100, 33, 14, 8
                cols = sai[c0:c0 + COLS_CE]
                rows = ent[r0:r0 + LINHAS_CE]
                larg, alt = wc + wo * len(cols), hh + h * len(rows)
                R(sp, x0, y0 - alt, x0 + larg, y0, "SDAI-TABELA")
                L(sp, (x0, y0 - hh), (x0 + larg, y0 - hh), "SDAI-TABELA")
                T(sp, "ENTRADA (CAUSA)", x0 + 2, y0 - hh / 2, 2.4, TA.MIDDLE_LEFT)
                for j, s in enumerate(cols):
                    xc = x0 + wc + wo * j
                    L(sp, (xc, y0), (xc, y0 - alt), "SDAI-TABELA")
                    partes = _quebrar(f"{s['rotulo']} ({s['funcao']})", 15)
                    for k, pz in enumerate(partes):
                        T(sp, pz, xc + wo / 2, y0 - hh / 2 + (len(partes) - 1) * 1.5 - k * 3.0, 1.9, TA.MIDDLE_CENTER)
                for i, e in enumerate(rows):
                    yy = y0 - hh - h * (i + 1)
                    L(sp, (x0, yy), (x0 + larg, yy), "SDAI-TABELA")
                    T(sp, e["rotulo"][:48], x0 + 2, yy + h / 2, 2.2, TA.MIDDLE_LEFT)
                    for j in range(len(cols)):
                        m = marc.get((r0 + i, c0 + j))
                        if m and m["valor"]:
                            T(sp, "X*" if m["manual"] else "X", x0 + wc + wo * j + wo / 2, yy + h / 2, 3.0,
                              TA.MIDDLE_CENTER)
                T(sp, "X = ação automática (regra função/evento + zona de alarme). "
                      "X* = ajuste manual.", x0, y0 - alt - 8, 2.2, TA.LEFT, "TEXTO3")


def _quebrar(s, n):
    palavras, linhas, atual = str(s).split(), [], ""
    for p in palavras:
        if len(atual) + len(p) + 1 > n and atual:
            linhas.append(atual)
            atual = p
        else:
            atual = (atual + " " + p).strip()
    if atual:
        linhas.append(atual)
    return linhas[:3]
