"""Cria a planilha de entrada modelo (com o exemplo da casa de bombas preenchido)."""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation

from .dados import CAMPOS_PROJETO
from .catalogo import (TIPOS, PERFIS, PERFIS_PENDENTES, EVENTOS_MM, EVENTO_PADRAO_MM,
                       REGRAS_CAUSA_EFEITO_PADRAO)

CAB = PatternFill("solid", fgColor="1F4E78")
FONTE_CAB = Font(bold=True, color="FFFFFF")

EXEMPLO_PROJETO = {
    "tecnologia": "NFS-320", "cliente": "CLIENTE",
    "obra_1": "EXEMPLO - CASA DE BOMBAS, SUBESTAÇÃO E SALA DE CONTROLE",
    "obra_2": "Endereço da obra", "obra_3": "Cidade / Estado",
    "num_tipo": "DT", "num_discip": "EI", "num_projeto": "0000-26-0001", "num_seq": "001",
    "rev": "0", "projetista": "RAFAEL CASTRO", "escala": "S/E",
}
# Locais: código, linha1, linha2, pavimento, área (m²), maior dimensão (m), zona de detecção,
# zona de alarme. ZA01 cobre os locais A e C (zonas de detecção distintas, uma zona de alarme
# só) - demonstra "uma zona de alarme pode atender vários locais" (item 6 do pedido).
EXEMPLO_LOCAIS = [
    ("A", "ÁREA A", "CASA DE BOMBAS", "Térreo", 180.0, 18.0, "ZD-A", "ZA01"),
    ("B", "ÁREA B", "SUBESTAÇÃO", "Térreo", 90.0, 12.0, "ZD-B", "ZA02"),
    ("C", "ÁREA C", "SALA DE CONTROLE", "1º Pavimento", 60.0, 10.0, "ZD-C", "ZA01"),
]
EXEMPLO_ZONAS_ALARME = [
    ("ZA01", "Evacuação geral - casa de bombas e sala de controle"),
    ("ZA02", "Alerta - subestação"),
]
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
    ("MC", 17, "MC-17", "B", "NAC-R", "Alimenta NAC-R"), ("MR", 18, "MR-18", "B", "AC", "Desliga ventil."),
    ("ISO", None, "ISO-03", "C", "", ""), ("DF", 9, "DF-09", "C", "", ""), ("DF", 10, "DF-10", "C", "", ""),
    # MM-22: ponto de monitoração reservado (sem equipamento conectado ainda) — demonstra o
    # FMM-101 (modelo definido abaixo) sem combinar com o símbolo de equipamento conectado no
    # mesmo dispositivo (as duas coisas coexistem em qualquer linha real, mas desenhadas juntas
    # elas disputam o mesmo espaço compacto acima/abaixo do módulo — ver nota em desenho.py).
    # No meio da lista (não no fim da faixa), pra ter vizinhos normais dos dois lados.
    ("MM", 22, "MM-22", "C", "", ""),
    ("AM", 7, "AM-07", "C", "", ""), ("AM", 8, "AM-08", "C", "", ""), ("AM", 9, "AM-09", "C", "", ""),
    ("AM", 10, "AM-10", "C", "", ""), ("MR", 19, "MR-19", "C", "DP", "Fecha damper"),
    ("MR", 20, "MR-20", "C", "PO", "Libera portas"),
    # MC-21 não é origem de nenhum circuito NAC (ver EXEMPLO_CIRC) — equipamento conectado
    # desenha o símbolo de carga genérica em T6/T7 (ver desenho.simbolo_carga_generica).
    ("MC", 21, "MC-21", "C", "ELV", "Intertrava elevador"),
    # Isolador de fechamento do laço (item 6a): depois do último dispositivo, antes do cabo
    # retornar à central — regra nova, vale pra qualquer laço (ver dados._validar_locais_e_zonas).
    ("ISO", None, "ISO-04", "C", "", ""),
]
EXEMPLO_CIRC = [("NAC1", "NAC1", "A", "", "Evacuação", "ZA01"), ("NAC2", "NAC2", "C", "", "Alerta", "ZA01"),
                ("NAC-R", "MC-17", "B", "", "Evacuação", "ZA02")]
EXEMPLO_AV = [("NAC1", 1, "AV-01", "A"), ("NAC1", 2, "AV-02", "A"), ("NAC1", 3, "AV-03", "A"), ("NAC1", 4, "AV-04", "A"),
              ("NAC2", 1, "AV-05", "C"), ("NAC2", 2, "AV-06", "C"), ("NAC2", 3, "AV-07", "C"),
              ("NAC-R", 1, "AV-08", "B"), ("NAC-R", 2, "AV-09", "B"), ("NAC-R", 3, "AV-10", "B")]
# causa e efeito (item 8): evento por MM que não é o padrão "Alarme"; demais MM ficam "Alarme".
EXEMPLO_EVENTO_MM = {"MM-12": "Supervisão", "MM-14": "Falha", "MM-16": "Falha"}
# MR/MC usado como saída configurável (além das origens de NAC, que já saem pela aba Circuitos):
# tag -> (função, zonas de alarme). MC-17 já é origem de NAC-R (aba Circuitos) e não entra aqui
# de novo — "não conflatar os dois papéis" (item 8) só vale quando o módulo faz as duas coisas.
EXEMPLO_SAIDAS_MODULO = [
    ("MR-18", "Desligar HVAC", "ZA02"), ("MR-19", "Fechar damper", "ZA01"),
    ("MR-20", "Liberar portas", "ZA01"), ("MC-21", "Parar elevador", "ZA01"),
]
# ajuste manual: Supervisão de MM-12 (evento) força também o NAC1 (normalmente só Alarme aciona
# Evacuação) — demonstra a célula "X*" (ver gerador.desenhar_ce) e que o ajuste sobrevive a
# uma nova geração (dados.calcular_causa_efeito lê esta aba antes de recalcular).
EXEMPLO_MANUAL_CE = [("mm:MM-12", "nac:NAC1", "SIM")]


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

    ws = wb.create_sheet("Locais")
    _cabecalho(ws, ["Código", "Linha 1 (ex.: ÁREA A / prédio)", "Linha 2 (ex.: local / sala)", "Pavimento",
                    "Área (m²)", "Maior dimensão (m)", "Zona de detecção", "Zona de alarme"],
               [10, 34, 34, 16, 10, 14, 14, 14])
    for r in (EXEMPLO_LOCAIS if exemplo else []):
        ws.append(list(r))

    ws = wb.create_sheet("ZonasAlarme")
    _cabecalho(ws, ["Código (ex.: ZA01)", "Descrição"], [14, 50])
    for r in (EXEMPLO_ZONAS_ALARME if exemplo else []):
        ws.append(list(r))

    ws = wb.create_sheet("SLC")
    _cabecalho(ws, ["Laço", "Sequência no cabo", "Tipo", "Endereço (nº)", "Tag", "Local", "Modelo (opcional)",
                    "Equipamento conectado - TAG", "Equipamento conectado - Descrição", "Endereço fixado? (SIM/vazio)",
                    "Evento (MM)"],
               [7, 11, 7, 11, 11, 8, 22, 16, 26, 11, 16])
    dv = DataValidation(type="list", formula1='"' + ",".join(t for t in TIPOS if t != "AV") + '"')
    ws.add_data_validation(dv)
    dv.add("C2:C2000")
    dv_evento = DataValidation(type="list", formula1='"' + ",".join(EVENTOS_MM) + '"')
    ws.add_data_validation(dv_evento)
    dv_evento.add("K2:K2000")
    for i, (tipo, n, tag, local, cc, cd) in enumerate(EXEMPLO_SLC if exemplo else [], 1):
        # MM-22 no modelo exemplo com FMM-101 — mini módulo sem bornes (fiação por rabichos
        # coloridos, ver catalogo.MODELOS_FIO e desenho.d_caixa_fios) — demonstra o desenho
        # alternativo do MM ao lado do FMM-1 padrão (usado pelos demais MM do exemplo).
        modelo_linha = "FMM-101" if exemplo and tag == "MM-22" else ""
        evento = (EXEMPLO_EVENTO_MM.get(tag, EVENTO_PADRAO_MM) if exemplo and tipo == "MM" else "")
        ws.append([1, i, tipo, n, tag, local, modelo_linha, cc, cd, "", evento])

    ws = wb.create_sheet("Circuitos")
    _cabecalho(ws, ["Circuito", "Origem (NAC1..NAC4 da central ou tag do MC)", "Local", "ELR (vazio = padrão)",
                    "Função (Evacuação/Alerta/Abandono de supressão)", "Zonas de alarme (vírgula)"],
               [12, 40, 8, 22, 26, 20])
    for r in (EXEMPLO_CIRC if exemplo else []):
        ws.append(list(r))

    ws = wb.create_sheet("Avisadores")
    _cabecalho(ws, ["Circuito", "Sequência", "Tag", "Local", "Modelo"], [12, 11, 11, 8, 14])
    for c, s, t, a in (EXEMPLO_AV if exemplo else []):
        ws.append([c, s, t, a, "P2RL"])

    ws = wb.create_sheet("SaidasModulo")
    _cabecalho(ws, ["Tag (MR/MC do laço)", "Função", "Zonas de alarme (vírgula)"], [14, 26, 20])
    for r in (EXEMPLO_SAIDAS_MODULO if exemplo else []):
        ws.append(list(r))

    eventos_padrao = sorted({ev for evs in REGRAS_CAUSA_EFEITO_PADRAO.values() for ev in evs})
    ws = wb.create_sheet("RegrasCausaEfeito")
    _cabecalho(ws, ["Função"] + eventos_padrao, [22] + [14] * len(eventos_padrao))
    for funcao, eventos in REGRAS_CAUSA_EFEITO_PADRAO.items():
        ws.append([funcao] + ["X" if ev in eventos else "" for ev in eventos_padrao])

    ws = wb.create_sheet("CausaEfeitoManual")
    _cabecalho(ws, ["Entrada (zona:X ou mm:TAG)", "Saída (nac:X, mod:TAG ou rele:X)", "Valor (SIM/NAO)"], [20, 20, 12])
    for r in (EXEMPLO_MANUAL_CE if exemplo else []):
        ws.append(list(r))

    ws = wb.create_sheet("Instrucoes")
    ws.column_dimensions["A"].width = 110
    for linha in [
        "COMO PREENCHER",
        "Projeto: preencha a coluna Valor. Tecnologia disponível: " + ", ".join(PERFIS) + ".",
        "      Tag do painel: identifica a central no desenho (ex. CAI-01); sem espaços, até 12 caracteres.",
        "Revisoes: uma linha por revisão (máx. 5 no carimbo).",
        "Locais: código curto (A, B, SE01...), as duas linhas do rótulo no desenho, pavimento, área (m²) e maior",
        "      dimensão (m) do local, zona de detecção e zona de alarme (uma zona de alarme pode atender vários",
        "      locais/zonas de detecção; a zona de detecção fica dentro de uma única zona de alarme). Limites de",
        "      zona de detecção: 1600 m², 100 m, um só pavimento, 20 dispositivos de detecção (ver normas.py).",
        "ZonasAlarme: código (ex. ZA01) e descrição - toda zona de alarme usada em Locais precisa estar aqui.",
        "SLC: um dispositivo por linha, na ordem física do cabo (coluna Sequência). Tipos: DF, DT, AM, MM, MC, MR, ISO.",
        "      Isolador: um ISO antes do 1º dispositivo do laço, um em cada troca de local e um depois do último",
        "      dispositivo (antes do retorno) - falta de isolador dá erro e não gera o diagrama.",
        "      Endereço e Tag são calculados automaticamente pela posição no laço (detectores e módulos em faixas",
        "      separadas; ISO não consome endereço) - o que estiver digitado aqui é só informativo e é substituído,",
        "      com aviso. Para manter o número de um dispositivo já instalado (ampliação de sistema existente),",
        "      digite o Endereço (nº) e marque 'SIM' em Endereço fixado; os demais pulam esse número ao contar.",
        "      Equipamento conectado (TAG/Descrição): opcional, só MM/MC/MR - diagrama é gerado vazio sem",
        "      erro nem aviso. TAG é texto livre (ex. FS-01, PSH-1203), até 12 caracteres; Descrição até 30.",
        "      MC origem de NAC: se preenchidas, viram só um rótulo junto ao módulo (a ligação do circuito",
        "      já é desenhada); nos demais casos desenham o símbolo de equipamento conectado (contato do",
        "      MM, carga do MC standalone, relé reversível do MR).",
        "Circuitos: NAC da central (Origem = NAC1..NAC4) ou NAC de módulo de controle (Origem = tag do MC, ex. MC-17).",
        "      Função (Evacuação/Alerta/Abandono de supressão) e Zonas de alarme (códigos da aba ZonasAlarme,",
        "      separados por vírgula) definem a coluna do circuito na matriz de causa e efeito (ver abaixo).",
        "Avisadores: um por linha, com o circuito e a sequência no cabo. Tag calculada automaticamente"
        " ({circuito}AVnn); a digitada aqui é só informativa.",
        "SaidasModulo: um MR ou MC do laço usado como saída própria (além de, ou em vez de, origem de NAC),",
        "      com Função (Desligar HVAC/Fechar damper/Liberar portas/Liberar agente/Parar elevador/Partir",
        "      bomba/Outra) e Zonas de alarme (vírgula).",
        "Causa e efeito (item 8): não há mais aba manual - a matriz é CALCULADA a partir dos dados acima.",
        "      Entradas: uma por zona de detecção com DF/DT/AM (evento fixo Alarme) + uma por módulo MM (evento",
        "      escolhido na coluna 'Evento (MM)' da aba SLC: Alarme, Supervisão, Falha, Disparo (supressão) ou",
        "      Pré-alarme). Saídas: cada circuito NAC + cada linha de SaidasModulo + os 3 relés fixos da central",
        "      (ALARM/TROUBLE/SUPERVISORY, valem pra qualquer zona). X automático quando a aba RegrasCausaEfeito",
        "      liga o evento da entrada à função da saída E a zona de alarme da entrada está nas zonas da saída",
        "      (relé da central sempre bate, não é restrito a uma zona).",
        "RegrasCausaEfeito: tabela editável função x evento (X = este evento aciona esta função). Vem preenchida",
        "      com uma sugestão inicial - ajuste conforme o projeto.",
        "CausaEfeitoManual: força (SIM) ou impede (NAO) uma célula específica da matriz, por cima do automático -",
        "      Entrada = 'zona:CÓDIGO' ou 'mm:TAG'; Saída = 'nac:CIRCUITO', 'mod:TAG' ou 'rele:ALARM/TROUBLE/SUPERVISORY'.",
    ]:
        ws.append([linha])
    wb.save(caminho)
    return caminho
