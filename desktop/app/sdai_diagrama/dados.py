"""Leitura e validação da planilha de entrada (.xlsx)."""
import datetime
import openpyxl

from .catalogo import TIPOS, PERFIS, PERFIS_PENDENTES, ELR_MODULO, endereco

CAMPOS_PROJETO = [
    ("tecnologia", "Tecnologia / central", "NFS-320"),
    ("cliente", "Cliente", "CLIENTE"),
    ("obra_1", "Obra - linha 1", ""),
    ("obra_2", "Obra - linha 2 (endereço)", ""),
    ("obra_3", "Obra - linha 3 (cidade / estado)", ""),
    ("titulo1", "Título 1", "SISTEMA DE DETECÇÃO E ALARME DE INCÊNDIO - SDAI"),
    ("titulo2", "Título 2", "DIAGRAMA TRIFILAR DE INTERLIGAÇÃO"),
    ("documento", "Número do documento", ""),
    ("num_tipo", "Nº PREVENT - tipo", "DT"),
    ("num_discip", "Nº PREVENT - disciplina", "EI"),
    ("num_projeto", "Nº PREVENT - projeto", "0000-00-0000"),
    ("num_seq", "Nº PREVENT - sequencial", "001"),
    ("rev", "Revisão", "0"),
    ("projetista", "Projetista", ""),
    ("escala", "Escala", "S/E"),
]


class ErroEntrada(Exception):
    pass


def _txt(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.strftime("%d/%m/%y")
    return str(v).strip()


def _linhas(ws):
    """linhas de dados (a partir da 2ª), ignorando linhas vazias"""
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row and any(c not in (None, "") for c in row):
            yield row


def ler_planilha(caminho):
    wb = openpyxl.load_workbook(caminho, data_only=True)
    falta = [n for n in ("Projeto", "Areas", "SLC", "Circuitos", "Avisadores") if n not in wb.sheetnames]
    if falta:
        raise ErroEntrada(f"Abas ausentes na planilha: {', '.join(falta)}")

    # projeto
    vals = {}
    for row in _linhas(wb["Projeto"]):
        vals[_txt(row[0])] = _txt(row[2] if len(row) > 2 else None)
    proj = {k: vals.get(k, padrao) or padrao for k, _, padrao in CAMPOS_PROJETO}
    proj["tecnologia"] = proj["tecnologia"].upper().replace("NOTIFIER", "").strip()
    proj["obra"] = [proj.pop("obra_1"), proj.pop("obra_2"), proj.pop("obra_3")]
    if not proj["documento"]:
        proj["documento"] = f"{proj['num_tipo']}-{proj['num_discip']}-{proj['num_projeto']}-{proj['num_seq']}"
    revs = []
    if "Revisoes" in wb.sheetnames:
        for row in _linhas(wb["Revisoes"]):
            revs.append(tuple(_txt(c) for c in (list(row) + [None] * 8)[:8]))
    proj["revisoes"] = revs or [(proj["rev"], "A", "EMISSÃO INICIAL", "", "", "", "", "")]

    areas = {}
    for row in _linhas(wb["Areas"]):
        areas[_txt(row[0])] = (_txt(row[1]).upper(), _txt(row[2]).upper() if len(row) > 2 else "")

    slc = []
    for i, row in enumerate(_linhas(wb["SLC"]), 2):
        row = list(row) + [None] * 9
        slc.append({"linha": i, "laco": int(row[0] or 1), "seq": int(row[1] or 0), "tipo": _txt(row[2]).upper(),
                    "num": row[3], "tag": _txt(row[4]), "area": _txt(row[5]), "modelo": _txt(row[6]),
                    "campo_cod": _txt(row[7]), "campo_desc": _txt(row[8])})

    circuitos = []
    for i, row in enumerate(_linhas(wb["Circuitos"]), 2):
        row = list(row) + [None] * 4
        circuitos.append({"linha": i, "circuito": _txt(row[0]), "origem": _txt(row[1]).upper(),
                          "area": _txt(row[2]), "elr": _txt(row[3])})

    avisadores = []
    for i, row in enumerate(_linhas(wb["Avisadores"]), 2):
        row = list(row) + [None] * 5
        avisadores.append({"linha": i, "circuito": _txt(row[0]), "seq": int(row[1] or 0), "tag": _txt(row[2]),
                           "area": _txt(row[3]), "modelo": _txt(row[4]) or TIPOS["AV"][1]})

    ce = {"entradas": [], "saidas": [], "marcas": {}}
    if "CausaEfeito" in wb.sheetnames:
        ws = wb["CausaEfeito"]
        cab = [_txt(c) for c in next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
        ce["saidas"] = [c for c in cab[1:] if c]
        for i, row in enumerate(_linhas(ws)):
            ce["entradas"].append(_txt(row[0]))
            for j, v in enumerate(row[1:1 + len(ce["saidas"])]):
                if _txt(v).upper() in ("X", "SIM", "1"):
                    ce["marcas"][(i, j)] = True

    return {"projeto": proj, "areas": areas, "slc": slc, "circuitos": circuitos,
            "avisadores": avisadores, "ce": ce}


def validar(d):
    """completa campos derivados e devolve (erros, avisos)"""
    erros, avisos = [], []
    tec = d["projeto"]["tecnologia"]
    if tec not in PERFIS:
        if tec in PERFIS_PENDENTES:
            erros.append(f"Tecnologia {tec}: perfil de bornes ainda não cadastrado (disponível: {', '.join(PERFIS)}).")
        else:
            erros.append(f"Tecnologia '{tec}' desconhecida. Use uma de: {', '.join(PERFIS)}.")
        return erros, avisos
    pf = PERFIS[tec]

    for cod in {x["area"] for x in d["slc"] + d["circuitos"] + d["avisadores"]} - set(d["areas"]):
        erros.append(f"Área '{cod}' usada mas não cadastrada na aba Areas.")

    vistos_end, vistos_seq, tags = {}, set(), {}
    cont = {}
    for x in d["slc"]:
        ref = f"SLC linha {x['linha']}"
        if x["tipo"] not in TIPOS or x["tipo"] == "AV":
            erros.append(f"{ref}: tipo '{x['tipo']}' inválido (use {', '.join(t for t in TIPOS if t != 'AV')}).")
            continue
        if x["laco"] < 1 or x["laco"] > pf["lacos"]:
            erros.append(f"{ref}: laço {x['laco']} não existe na {pf['nome']} (laços: 1 a {pf['lacos']}).")
        if (x["laco"], x["seq"]) in vistos_seq:
            erros.append(f"{ref}: sequência {x['seq']} repetida no laço {x['laco']}.")
        vistos_seq.add((x["laco"], x["seq"]))
        if not x["tag"]:
            erros.append(f"{ref}: tag em branco.")
        elif x["tag"] in tags:
            erros.append(f"{ref}: tag {x['tag']} repetida (linha {tags[x['tag']]}).")
        tags[x["tag"]] = x["linha"]
        if x["tipo"] == "ISO":
            x["end"] = "-"
        else:
            try:
                n = int(x["num"])
            except (TypeError, ValueError):
                erros.append(f"{ref}: endereço em branco ou inválido para {x['tag']}.")
                x["end"] = "-"
                continue
            det = TIPOS[x["tipo"]][2]
            lim = pf["det_por_laco"] if det else pf["mod_por_laco"]
            if not 1 <= n <= lim:
                erros.append(f"{ref}: endereço {n} fora da faixa 1 a {lim}.")
            x["end"] = endereco(pf, x["laco"], x["tipo"], n)
            if x["end"] in vistos_end:
                erros.append(f"{ref}: endereço {x['end']} repetido (linha {vistos_end[x['end']]}).")
            vistos_end[x["end"]] = x["linha"]
            k = (x["laco"], det)
            cont[k] = cont.get(k, 0) + 1
        if x["campo_cod"] and x["tipo"] not in ("MM", "MR", "MC"):
            avisos.append(f"{ref}: equipamento de campo ignorado em {x['tipo']} ({x['tag']}).")
            x["campo_cod"] = ""
    for (laco, det), n in cont.items():
        lim = pf["det_por_laco"] if det else pf["mod_por_laco"]
        if n > lim:
            erros.append(f"Laço {laco}: {n} {'detectores' if det else 'módulos'} (limite {lim}).")

    nacs_central = {n for n, _, _ in pf["nacs"]}
    usados = {}
    circ_nomes = set()
    for c in d["circuitos"]:
        ref = f"Circuitos linha {c['linha']}"
        if c["circuito"] in circ_nomes:
            erros.append(f"{ref}: circuito {c['circuito']} repetido.")
        circ_nomes.add(c["circuito"])
        o = c["origem"].replace(" ", "")
        if o.startswith("NAC") and o[3:].isdigit():
            c["origem_tipo"], c["origem_num"] = "CENTRAL", int(o[3:])
            if c["origem_num"] not in nacs_central:
                erros.append(f"{ref}: a {pf['nome']} não tem saída {c['origem']}.")
            if c["origem_num"] in usados:
                erros.append(f"{ref}: saída {c['origem']} já usada pelo circuito {usados[c['origem_num']]}.")
            usados[c["origem_num"]] = c["circuito"]
            c["elr"] = c["elr"] or pf["elr_nac"]
        else:
            c["origem_tipo"], c["origem_num"], c["origem_tag"] = "MODULO", None, c["origem"]
            mod = next((x for x in d["slc"] if x["tag"].upper() == c["origem"]), None)
            if not mod:
                erros.append(f"{ref}: origem '{c['origem']}' não é NAC da central nem tag de módulo do laço.")
            elif mod["tipo"] != "MC":
                erros.append(f"{ref}: origem {mod['tag']} é {mod['tipo']}; só módulo de controle (MC) alimenta NAC.")
            else:
                c["origem_tag"] = mod["tag"]
                if not mod["campo_cod"]:
                    mod["campo_cod"], mod["campo_desc"] = c["circuito"], "Ver circuitos NAC"
            c["elr"] = c["elr"] or ELR_MODULO
    for x in d["slc"]:
        if x["tipo"] in ("MM", "MR", "MC") and not x["campo_cod"]:
            avisos.append(f"SLC linha {x['linha']}: módulo {x['tag']} sem equipamento de campo (colunas H/I).")
    for a in d["avisadores"]:
        if a["circuito"] not in circ_nomes:
            erros.append(f"Avisadores linha {a['linha']}: circuito '{a['circuito']}' não cadastrado em Circuitos.")
    for c in d["circuitos"]:
        if not any(a["circuito"] == c["circuito"] for a in d["avisadores"]):
            avisos.append(f"Circuito {c['circuito']} sem avisadores.")
    d["avisadores"].sort(key=lambda a: (a["circuito"], a["seq"]))
    if not d["slc"]:
        erros.append("Nenhum dispositivo na aba SLC.")
    for x in d["slc"]:
        x.setdefault("end", "-")
    return erros, avisos
