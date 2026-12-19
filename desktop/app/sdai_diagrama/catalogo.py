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

# bornes de campo dos módulos (posição x relativa, nome) — bornes físicos do módulo, sempre
# desenhados; o que está (ou não) ligado neles é outro assunto (ver desenho.simbolo_* e
# gerador.Gerador.item, "equipamento conectado").
CAMPO_BORNES = {"MM": [(2.6, "T7"), (5.2, "T6")], "MR": [(2.6, "T10"), (5.2, "T8")], "MC": [(2.6, "T6"), (5.2, "T7")]}

ELR_MODULO = "ELR 47 kΩ"

# ---------------------------------------------------------------- causa e efeito (item 8)
# Eventos possíveis de um módulo de monitoração (MM); DF/DT/AM só têm "Alarme" (fixo, não
# escolhível - por isso não entram nesta lista).
EVENTOS_MM = ["Alarme", "Supervisão", "Falha", "Disparo (supressão)", "Pré-alarme"]
EVENTO_PADRAO_MM = "Alarme"

# Funções de saída por tipo: NAC (circuito) ou MR/MC usado como saída configurável.
FUNCOES_NAC = ["Evacuação", "Alerta", "Abandono de supressão"]
FUNCOES_MODULO = ["Desligar HVAC", "Fechar damper", "Liberar portas", "Liberar agente",
                  "Parar elevador", "Partir bomba", "Outra"]

# Relés fixos da central (saídas implícitas, sempre presentes, função não configurável,
# valem pra todas as zonas de alarme - são supervisório/geral do prédio, não de uma zona só).
RELES_CENTRAL_FUNCAO = {"ALARM": "Alarme geral", "TROUBLE": "Falha", "SUPERVISORY": "Supervisão"}

# Regras padrão função -> eventos que a acionam (tabela editável pelo usuário - isto é só o
# valor inicial/sugerido). Fontes literais do pedido do Rafael: "Evacuação <- Alarme" e
# "Liberar agente <- Disparo". [ATENÇÃO] "Disparo (supressão)" é descrito como o evento de um
# MM que CONFIRMA que o agente já foi liberado (ex. pressostato) - usá-lo como gatilho de
# "Liberar agente" (a própria função que libera o agente) é circular à primeira vista. Mantido
# exatamente como pedido (não "corrigido" por conta própria) - conferir com o Rafael se a
# intenção era outro evento (ex. "Alarme" de um detector de sala de supressão).
REGRAS_CAUSA_EFEITO_PADRAO = {
    "Evacuação": ["Alarme"],
    "Alerta": ["Pré-alarme", "Supervisão"],
    "Abandono de supressão": ["Disparo (supressão)"],
    "Desligar HVAC": ["Alarme"],
    "Fechar damper": ["Alarme"],
    "Liberar portas": ["Alarme"],
    "Liberar agente": ["Disparo (supressão)"],
    "Parar elevador": ["Alarme"],
    "Partir bomba": ["Alarme"],
    "Outra": [],
    "Alarme geral": ["Alarme"],
    "Falha": ["Falha"],
    "Supervisão": ["Supervisão"],
}

# Modelos sem bornes físicos — fiação por rabichos coloridos (manual SLC 51253PO, fig. 6.3).
# Estrutura ADITIVA: só modelos aqui usam o desenho por fio (desenho.d_caixa_fios); qualquer
# outro modelo (inclusive outros MM) continua no desenho por borne de sempre (d_caixa).
# Cada ponto: (nome do rabicho, cor ACI, função). Cores dadas pelo Rafael: VM=1 (vermelho),
# PT=7 (preto), VI=6 (magenta — substitui violeta, não há ACI violeta padrão), AM=2 (amarelo).
MODELOS_FIO = {
    "FMM-101": [("VM", 1, "SLC+"), ("PT", 7, "SLC-"), ("VI", 6, "IDC+"), ("AM", 2, "IDC-")],
}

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


# ---------------------------------------------------------------- endereço e tag automáticos
# Formato das tags automáticas — mude só aqui se precisar (pedido: "deixe o formato em uma
# constante fácil de mudar"). Endereço (campo "end") continua no formato de `endereco()`
# acima (ex.: "1D001"), específico de cada fabricante; a tag é sempre no mesmo padrão,
# independente do perfil, porque identifica o dispositivo no desenho/planilha/matriz.
def formatar_tag_dispositivo(laco, tipo, numero):
    return f"L{laco}{tipo}{numero:03d}"


def formatar_tag_isolador(laco, numero):
    return f"L{laco}ISO{numero:02d}"


def formatar_tag_avisador(circuito, numero):
    return f"{circuito}AV{numero:02d}"


def atribuir_enderecos_e_tags(perfil, dispositivos):
    """Atribui número de endereço, string de endereço (`endereco()`) e tag automática a
    cada dispositivo do laço SLC, pela POSIÇÃO na lista — nunca por número digitado, exceto
    nas linhas com `endereco_fixado` (ampliação de sistema existente).

    `dispositivos`: lista de dicts, já ORDENADA na ordem desejada (ordem de "sequencia"
    dentro de cada laço — esta função não reordena, só numera na ordem em que aparece),
    cada um com as chaves:
      - "id": qualquer identificador, só para as mensagens de erro (não entra no cálculo)
      - "laco": int
      - "tipo": DF/DT/AM/MM/MC/MR/ISO
      - "endereco_fixado": bool — linha com o número digitado manualmente
      - "numero_endereco": int ou None — usado só quando endereco_fixado é True

    Devolve `(dispositivos_atualizados, erros)`: uma NOVA lista de dicts (cópias — não
    modifica a lista recebida), cada uma com "numero_endereco", "endereco" e "tag"
    preenchidos. ISO não tem numero_endereco/endereco (fica "-" — não consome número de
    detector/módulo), só uma tag numerada à parte, por laço.

    Perfis Notifier (`formato_endereco == "notifier"`): detectores e módulos têm faixas
    independentes (TIPOS[tipo][2] = detector?), cada uma 1..limite_do_perfil. Outros formatos
    (ex.: Simplex, quando cadastrado): faixa única 1..250 combinando detectores e módulos —
    ainda não há perfil assim em `PERFIS`, então este ramo não roda hoje; ao cadastrar um,
    ajustar o limite combinado se o manual especificar outro valor.

    Linha fixada mantém o número digitado; as demais PULAM esse número ao contar (servem
    pra ampliar um sistema já instalado sem renumerar o que já existe). Validação de faixa e
    de repetição roda só nas linhas fixadas — as automáticas não podem ser inválidas por
    construção, já que a contagem pula qualquer número já tomado por uma fixada.
    """
    erros = []
    resultado = [dict(d) for d in dispositivos]

    por_laco: dict[int, list[dict]] = {}
    for d in resultado:
        por_laco.setdefault(d["laco"], []).append(d)

    for laco, itens in por_laco.items():
        notifier = perfil["formato_endereco"] == "notifier"
        # contador[True] = detectores, contador[False] = módulos (ou um único "combinado"
        # quando o formato não separa faixas — ver docstring).
        fixados: dict[bool, set[int]] = {True: set(), False: set()}
        for d in itens:
            if d["tipo"] == "ISO" or not d.get("endereco_fixado"):
                continue
            det = TIPOS[d["tipo"]][2] if notifier else "combinado"
            n = d.get("numero_endereco")
            if n is None:
                erros.append(f"{d.get('id', '?')}: endereço fixado sem número informado.")
                continue
            lim = (perfil["det_por_laco"] if det else perfil["mod_por_laco"]) if notifier \
                else perfil.get("endereco_unico_por_laco", 250)
            if not (1 <= n <= lim):
                erros.append(f"{d.get('id', '?')}: endereço fixado {n} fora da faixa 1 a {lim}.")
            if n in fixados[det]:
                erros.append(f"{d.get('id', '?')}: endereço fixado {n} repetido no laço {laco}.")
            fixados[det].add(n)

        contador: dict[bool, int] = {True: 0, False: 0}
        contador_iso = 0
        for d in itens:
            if d["tipo"] == "ISO":
                contador_iso += 1
                d["numero_endereco"] = None
                d["endereco"] = "-"
                d["tag"] = formatar_tag_isolador(laco, contador_iso)
                continue
            det = TIPOS[d["tipo"]][2] if notifier else "combinado"
            if d.get("endereco_fixado") and d.get("numero_endereco") is not None:
                numero = d["numero_endereco"]
            else:
                contador[det] += 1
                while contador[det] in fixados[det]:
                    contador[det] += 1
                numero = contador[det]
            d["numero_endereco"] = numero
            d["endereco"] = endereco(perfil, laco, d["tipo"], numero)
            d["tag"] = formatar_tag_dispositivo(laco, d["tipo"], numero)

        if notifier:
            for det, rotulo, lim in ((True, "detectores", perfil["det_por_laco"]),
                                      (False, "módulos", perfil["mod_por_laco"])):
                total = sum(1 for d in itens if d["tipo"] != "ISO" and TIPOS[d["tipo"]][2] == det)
                if total > lim:
                    erros.append(f"Laço {laco}: {total} {rotulo} (limite {lim}).")
        else:
            lim = perfil.get("endereco_unico_por_laco", 250)
            total = sum(1 for d in itens if d["tipo"] != "ISO")
            if total > lim:
                erros.append(f"Laço {laco}: {total} dispositivos endereçáveis (limite {lim}).")

    return resultado, erros


def atribuir_tags_avisadores(avisadores):
    """Mesma lógica de numeração automática, para os avisadores de um circuito NAC: tag =
    `formatar_tag_avisador(circuito, nº)`, numerado na ordem da lista (já ordenada por
    "sequencia"), reiniciando a contagem a cada circuito. `avisadores`: lista de dicts com
    "circuito" e "sequencia". Devolve uma NOVA lista (cópias) com "tag" preenchida."""
    resultado = [dict(a) for a in avisadores]
    contador: dict[str, int] = {}
    for a in resultado:
        contador[a["circuito"]] = contador.get(a["circuito"], 0) + 1
        a["tag"] = formatar_tag_avisador(a["circuito"], contador[a["circuito"]])
    return resultado
