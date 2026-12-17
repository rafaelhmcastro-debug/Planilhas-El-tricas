"""Catálogo de dispositivos e perfis de central (bornes conforme manuais do fabricante)."""

# tipo -> (descrição, modelo padrão, ocupa endereço de detector?)
TIPOS = {
    "DF": ("Detector óptico de fumaça", "FSP-951 + base B210LP", True),
    "DT": ("Detector termovelocimétrico", "FST-951R + base B210LP", True),
    "AM": ("Acionador manual endereçável", "NBG-12LX", False),
    "MM": ("Módulo de monitoração", "FMM-1", False),
    "MC": ("Módulo de controle (NAC)", "FCM-1", False),
    "MR": ("Módulo de relé", "FRM-1", False),
    "ISO": ("Módulo isolador de laço", "ISO-X", None),
    "AV": ("Avisador audiovisual", "P2RL", None),
}

BORNES_TXT = {
    "DF": "Base B210LP: bornes + e - (entrada e saída no mesmo borne). Endereço: chaves rotativas DEZ/UNI no detector.",
    "DT": "Base B210LP: bornes + e -. Endereço: chaves rotativas DEZ/UNI no detector.",
    "AM": "Borne 1 = SLC (-), borne 2 = SLC (+). Endereço: chaves rotativas DEZ/UNI.",
    "MM": "T1 SLC-, T2 SLC+, T7 IDC+, T6 IDC- (classe B, ELR 47 kΩ). Chaves DEZ/UNI.",
    "MC": "T1 SLC-, T2 SLC+, T10 24V+, T11 24V-, T6 NAC+, T7 NAC- (ELR 47 kΩ). Jumper J1.",
    "MR": "T1 SLC-, T2 SLC+. Contato 1: T10 C, T9 NF, T8 NA. Contato 2: T7 C, T6 NF, T5 NA.",
    "ISO": "T1 entrada (-), T2 entrada (+), T3 saída (-), T4 saída (+). Ligado em série no laço.",
    "AV": "Bornes + / - conforme instrução do fabricante (não constam nos manuais fornecidos).",
}

# bornes de campo dos módulos (posição x relativa, nome) e nota no equipamento de campo
CAMPO_BORNES = {"MM": [(2.6, "T7"), (5.2, "T6")], "MR": [(2.6, "T10"), (5.2, "T8")], "MC": [(2.6, "T6"), (5.2, "T7")]}
CAMPO_NOTA = {"MM": "ELR 47k", "MR": "C / NA", "MC": ""}

ELR_MODULO = "ELR 47 kΩ"

# ---------------------------------------------------------------- perfis de central
PERFIS = {
    "NFS-320": {
        "fabricante": "NOTIFIER",
        "nome": "NOTIFIER NFS-320",
        "lacos": 1,
        "det_por_laco": 159,
        "mod_por_laco": 159,
        "formato_endereco": "notifier",     # LDnnn / LMnnn
        "slc": [{"laco": 1, "saida": ("TB13 SLC B (saída)", ("B+", "B-")),
                 "retorno": ("TB13 SLC A (retorno)", ("A+", "A-")), "bornes_txt": "TB13"}],
        "nacs": [  # número, borne, pinos
            (1, "TB9 NAC#1", ("B+", "B-")), (2, "TB8 NAC#2", ("B+", "B-")),
            (3, "TB7 NAC#3", ("B+", "B-")), (4, "TB6 NAC#4", ("B+", "B-")),
        ],
        "elr_nac": "ELR 2,2 kΩ 1/2 W",
        "aux24": ("TB10 24V NONRESET", ("+", "-")),
        "reles": [("TB4", "ALARM"), ("TB4", "TROUBLE"), ("TB5", "SUPERVISORY"), ("TB5", "SECURITY")],
        "rele_txt": ["Relés Form-C da placa", "2 A / 30 Vcc (resistivo)"],
        "alimentacao": ("TB1 (CPS-24)", "TB3 (CPS-24)"),
        "chaves": [("SW1 (placa)", "Alarme backup NAC#1"), ("SW2 (placa)", "Alarme backup NAC#2"),
                   ("SW3 (placa)", "Alarme backup NAC#3"), ("SW4 (placa)", "Alarme backup NAC#4"),
                   ("SW1 (fonte)", "Detecção de falha de aterramento"), ("JP1", "Falha de aterramento do SLC")],
        "limite_corrente": "TB10, TB2 e os 4 NACs: máximo 3,0 A em repouso e 6,0 A em alarme.",
        "manuais": "NFS-320 (52745PO:M2) e SLC (51253PO:U2)",
        "supervisao_24v": "Supervisão da alimentação 24 Vcc por código de tipo FlashScan "
                          "(manual SLC 51253PO, A.2.1): sem relé EOLR-1. Jumper J1 do FCM-1 mantido.",
    },
}
# perfis previstos (bornes ainda a cadastrar a partir dos manuais)
PERFIS_PENDENTES = ["NFS2-640", "NFS2-3030", "N16", "SIMPLEX 4007ES", "SIMPLEX 4010ES", "SIMPLEX 4100ES"]


def endereco(perfil, laco, tipo, numero):
    if tipo in ("ISO", "AV") or numero in (None, ""):
        return "-"
    det = TIPOS[tipo][2]
    if perfil["formato_endereco"] == "notifier":
        return f"{laco}{'D' if det else 'M'}{int(numero):03d}"
    return f"{laco}.{int(numero):03d}"


def chaves(end):
    """posição das chaves rotativas DEZ/UNI para o endereço Notifier LDnnn / LMnnn"""
    if not end or len(end) < 3 or not end[2:].isdigit():
        return ""
    n = int(end[2:])
    return f"DEZ {n // 10}  UNI {n % 10}"
