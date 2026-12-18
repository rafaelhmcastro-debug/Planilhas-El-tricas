"""Cria a planilha de entrada modelo (com o exemplo da casa de bombas preenchido)."""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation

from .dados import CAMPOS_PROJETO
from .catalogo import TIPOS, PERFIS, PERFIS_PENDENTES

CAB = PatternFill("solid", fgColor="1F4E78")
FONTE_CAB = Font(bold=True, color="FFFFFF")

EXEMPLO_PROJETO = {
    "tecnologia": "NFS-320", "cliente": "CLIENTE",
    "obra_1": "EXEMPLO - CASA DE BOMBAS, SUBESTAÇÃO E SALA DE CONTROLE",
    "obra_2": "Endereço da obra", "obra_3": "Cidade / Estado",
    "num_tipo": "DT", "num_discip": "EI", "num_projeto": "0000-26-0001", "num_seq": "001",
    "rev": "0", "projetista": "RAFAEL CASTRO", "escala": "S/E",
}
EXEMPLO_AREAS = [("A", "ÁREA A", "CASA DE BOMBAS"), ("B", "ÁREA B", "SUBESTAÇÃO"), ("C", "ÁREA C", "SALA DE CONTROLE")]
EXEMPLO_SLC = [
    ("ISO", None, "ISO-01", "A", "", ""), ("DF", 1, "DF-01", "A", "", ""), ("DF", 2, "DF-02", "A", "", ""),
    ("DF", 3, "DF-03", "A", "", ""), ("DT", 4, "DT-04", "A", "", ""), ("AM", 1, "AM-01", "A", "", ""),
    ("AM", 2, "AM-02", "A", "", ""), ("AM", 3, "AM-03", "A", "", ""),
    ("MM", 11, "MM-11", "A", "FS", "Chave de fluxo"), ("MM", 12, "MM-12", "A", "VS", "Superv. válvula"),
    ("MM", 13, "MM-13", "A", "BF", "Bomba em func."), ("MM", 14, "MM-14", "A", "BF", "Falha bomba"),
    ("ISO", None, "ISO-02", "B", "", ""), ("DF", 5, "DF-05", "B", "", ""), ("DF", 6, "DF-06", "B", "", ""),
    ("DF", 7, "DF-07", "B", "", ""), ("DT", 8, "DT-08", "B", "", ""), ("AM", 4, "AM-04", "B", "", ""),
    ("AM", 5, "AM-05", "B", "", ""), ("AM", 6, "AM-06", "B", "", ""),
    ("MM", 15, "MM-15", "B", "VESDA", "VESDA alarme"), ("MM", 16, "MM-16", "B", "VESDA", "VESDA falha"),
    ("MC", 17, "MC-17", "B", "NAC-R", "Ver circuitos NAC"), ("MR", 18, "MR-18", "B", "AC", "Desliga ventil."),
    ("ISO", None, "ISO-03", "C", "", ""), ("DF", 9, "DF-09", "C", "", ""), ("DF", 10, "DF-10", "C", "", ""),
    ("AM", 7, "AM-07", "C", "", ""), ("AM", 8, "AM-08", "C", "", ""), ("AM", 9, "AM-09", "C", "", ""),
    ("AM", 10, "AM-10", "C", "", ""), ("MR", 19, "MR-19", "C", "DP", "Fecha damper"),
    ("MR", 20, "MR-20", "C", "PO", "Libera portas"),
]
EXEMPLO_CIRC = [("NAC1", "NAC1", "A", ""), ("NAC2", "NAC2", "C", ""), ("NAC-R", "MC-17", "B", "")]
EXEMPLO_AV = [("NAC1", 1, "AV-01", "A"), ("NAC1", 2, "AV-02", "A"), ("NAC1", 3, "AV-03", "A"), ("NAC1", 4, "AV-04", "A"),
              ("NAC2", 1, "AV-05", "C"), ("NAC2", 2, "AV-06", "C"), ("NAC2", 3, "AV-07", "C"),
              ("NAC-R", 1, "AV-08", "B"), ("NAC-R", 2, "AV-09", "B"), ("NAC-R", 3, "AV-10", "B")]
EXEMPLO_CE_SAIDAS = ["NAC1 (Área A)", "NAC2 (Área C)", "NAC-R (Área B)", "MR-18 Desliga ventilação",
                     "MR-19 Fecha damper", "MR-20 Libera portas", "Relé ALARME da central", "Indicação supervisão/falha"]
EXEMPLO_CE = [
    ("Detectores Área A (1D001 a 1D004)", [0, 6]), ("Acionadores Área A (1M001 a 1M003)", [0, 1, 2, 5, 6]),
    ("Chave de fluxo MM-11 (1M011)", [0, 6]), ("Supervisão de válvula MM-12 (1M012)", [7]),
    ("Bomba em funcionamento MM-13 (1M013)", [7]), ("Falha de bomba MM-14 (1M014)", [7]),
    ("Detectores Área B (1D005 a 1D008)", [2, 3, 6]), ("Acionadores Área B (1M004 a 1M006)", [0, 1, 2, 3, 5, 6]),
    ("VESDA alarme MM-15 (1M015)", [2, 3, 6]), ("VESDA falha MM-16 (1M016)", [7]),
    ("Detectores Área C (1D009 e 1D010)", [1, 4, 6]), ("Acionadores Área C (1M007 a 1M010)", [0, 1, 2, 4, 5, 6]),
]


def _cabecalho(ws, nomes, larguras):
    ws.append(nomes)
    for i, (c, w) in enumerate(zip(ws[1], larguras), 1):
        c.fill, c.font = CAB, FONTE_CAB
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[c.column_letter].width = w
    ws.freeze_panes = "A2"


def criar_modelo(caminho, exemplo=True):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Projeto"
    _cabecalho(ws, ["Chave", "Campo", "Valor"], [14, 34, 60])
    for k, nome, padrao in CAMPOS_PROJETO:
        ws.append([k, nome, (EXEMPLO_PROJETO.get(k, padrao) if exemplo else padrao)])
    dv = DataValidation(type="list", formula1='"' + ",".join(list(PERFIS) + PERFIS_PENDENTES) + '"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("C2")
    ws.column_dimensions["A"].hidden = False

    ws = wb.create_sheet("Revisoes")
    _cabecalho(ws, ["Rev.", "T.E.", "Descrição", "Des.", "Proj.", "Ver.", "Apr.", "Data"], [6, 6, 40, 8, 8, 8, 8, 12])
    ws.append(["0", "A", "EMISSÃO INICIAL", "RC", "RC", "-", "-", "14/12/26"] if exemplo else ["0", "A", "EMISSÃO INICIAL"])

    ws = wb.create_sheet("Areas")
    _cabecalho(ws, ["Código", "Linha 1 (ex.: ÁREA A / prédio)", "Linha 2 (ex.: local / sala)"], [10, 34, 34])
    for r in (EXEMPLO_AREAS if exemplo else []):
        ws.append(list(r))

    ws = wb.create_sheet("SLC")
    _cabecalho(ws, ["Laço", "Sequência no cabo", "Tipo", "Endereço (nº)", "Tag", "Área", "Modelo (opcional)",
                    "Equip. de campo - código", "Equip. de campo - descrição", "Endereço fixado? (SIM/vazio)"],
               [7, 11, 7, 11, 11, 8, 22, 14, 26, 11])
    dv = DataValidation(type="list", formula1='"' + ",".join(t for t in TIPOS if t != "AV") + '"')
    ws.add_data_validation(dv)
    dv.add("C2:C2000")
    for i, (tipo, n, tag, area, cc, cd) in enumerate(EXEMPLO_SLC if exemplo else [], 1):
        ws.append([1, i, tipo, n, tag, area, "", cc, cd, ""])

    ws = wb.create_sheet("Circuitos")
    _cabecalho(ws, ["Circuito", "Origem (NAC1..NAC4 da central ou tag do MC)", "Área", "ELR (vazio = padrão)"],
               [12, 40, 8, 22])
    for r in (EXEMPLO_CIRC if exemplo else []):
        ws.append(list(r))

    ws = wb.create_sheet("Avisadores")
    _cabecalho(ws, ["Circuito", "Sequência", "Tag", "Área", "Modelo"], [12, 11, 11, 8, 14])
    for c, s, t, a in (EXEMPLO_AV if exemplo else []):
        ws.append([c, s, t, a, "P2RL"])

    ws = wb.create_sheet("CausaEfeito")
    _cabecalho(ws, ["Entrada (causa)"] + (EXEMPLO_CE_SAIDAS if exemplo else ["Saída 1", "Saída 2"]),
               [44] + [16] * (len(EXEMPLO_CE_SAIDAS) if exemplo else 2))
    for ent, marc in (EXEMPLO_CE if exemplo else []):
        ws.append([ent] + ["X" if j in marc else "" for j in range(len(EXEMPLO_CE_SAIDAS))])

    ws = wb.create_sheet("Instrucoes")
    ws.column_dimensions["A"].width = 110
    for linha in [
        "COMO PREENCHER",
        "Projeto: preencha a coluna Valor. Tecnologia disponível: " + ", ".join(PERFIS) + ".",
        "      Tag do painel: identifica a central no desenho (ex. CAI-01); sem espaços, até 12 caracteres.",
        "Revisoes: uma linha por revisão (máx. 5 no carimbo).",
        "Areas: código curto (A, B, SE01...) e as duas linhas do rótulo da área no desenho.",
        "SLC: um dispositivo por linha, na ordem física do cabo (coluna Sequência). Tipos: DF, DT, AM, MM, MC, MR, ISO.",
        "      Endereço e Tag são calculados automaticamente pela posição no laço (detectores e módulos em faixas",
        "      separadas; ISO não consome endereço) - o que estiver digitado aqui é só informativo e é substituído,",
        "      com aviso. Para manter o número de um dispositivo já instalado (ampliação de sistema existente),",
        "      digite o Endereço (nº) e marque 'SIM' em Endereço fixado; os demais pulam esse número ao contar.",
        "      Módulos MM/MR: informe o equipamento de campo (código curto e descrição).",
        "Circuitos: NAC da central (Origem = NAC1..NAC4) ou NAC de módulo de controle (Origem = tag do MC, ex. MC-17).",
        "Avisadores: um por linha, com o circuito e a sequência no cabo. Tag calculada automaticamente"
        " ({circuito}AVnn); a digitada aqui é só informativa.",
        "CausaEfeito: linha 1 = saídas; demais linhas = entradas, com X nas saídas acionadas.",
    ]:
        ws.append([linha])
    wb.save(caminho)
    return caminho
