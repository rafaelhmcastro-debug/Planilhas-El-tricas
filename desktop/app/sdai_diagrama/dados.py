"""Leitura e validação da planilha de entrada (.xlsx)."""
import datetime
import openpyxl

from .catalogo import (TIPOS, PERFIS, PERFIS_PENDENTES, ELR_MODULO, endereco,
                       atribuir_enderecos_e_tags, atribuir_tags_avisadores,
                       EVENTOS_MM, EVENTO_PADRAO_MM, FUNCOES_NAC, FUNCOES_MODULO,
                       RELES_CENTRAL_FUNCAO, REGRAS_CAUSA_EFEITO_PADRAO)
from .normas import (ZONA_DETECCAO_AREA_MAX_M2, ZONA_DETECCAO_DIMENSAO_MAX_M,
                     ZONA_DETECCAO_DISPOSITIVOS_MAX, PALAVRAS_ZONA_EXCLUSIVA)

FONTE_NORMAS = "memorial SDAI PREVENT / NBR 17240 [VERIFICAR NBR 17240:2024] / NFPA 72, prevalece o mais restritivo"

CAMPOS_PROJETO = [
    ("tecnologia", "Tecnologia / central", "NFS-320"),
    ("tag_painel", "Tag do painel / central", "CAI-01"),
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
    falta = [n for n in ("Projeto", "Locais", "SLC", "Circuitos", "Avisadores") if n not in wb.sheetnames]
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

    # Locais: código -> dict com o rótulo (linha1/linha2) e os dados de zona (todos os campos
    # novos são opcionais na planilha — ausência vira None, checado em validar()).
    def _num(v):
        try:
            return float(v) if v not in (None, "") else None
        except (TypeError, ValueError):
            return None

    locais = {}
    for row in _linhas(wb["Locais"]):
        row = list(row) + [None] * 8
        locais[_txt(row[0])] = {
            "linha1": _txt(row[1]).upper(), "linha2": _txt(row[2]).upper() if row[2] else "",
            "pavimento": _txt(row[3]), "area_m2": _num(row[4]), "maior_dimensao_m": _num(row[5]),
            "zona_deteccao": _txt(row[6]), "zona_alarme": _txt(row[7]),
        }

    zonas_alarme = {}
    if "ZonasAlarme" in wb.sheetnames:
        for row in _linhas(wb["ZonasAlarme"]):
            zonas_alarme[_txt(row[0])] = _txt(row[1]) if len(row) > 1 else ""

    slc = []
    for i, row in enumerate(_linhas(wb["SLC"]), 2):
        row = list(row) + [None] * 11
        slc.append({"linha": i, "laco": int(row[0] or 1), "seq": int(row[1] or 0), "tipo": _txt(row[2]).upper(),
                    "num": row[3], "tag": _txt(row[4]), "local": _txt(row[5]), "modelo": _txt(row[6]),
                    "campo_cod": _txt(row[7]), "campo_desc": _txt(row[8]),
                    "endereco_fixado": _txt(row[9]).upper() in ("X", "SIM", "1"),
                    "evento": _txt(row[10]) or EVENTO_PADRAO_MM})

    def _lista(v):
        return [p.strip() for p in _txt(v).split(",") if p.strip()]

    circuitos = []
    for i, row in enumerate(_linhas(wb["Circuitos"]), 2):
        row = list(row) + [None] * 6
        circuitos.append({"linha": i, "circuito": _txt(row[0]), "origem": _txt(row[1]).upper(),
                          "local": _txt(row[2]), "elr": _txt(row[3]),
                          "funcao": _txt(row[4]), "zonas_alarme": _lista(row[5])})

    avisadores = []
    for i, row in enumerate(_linhas(wb["Avisadores"]), 2):
        row = list(row) + [None] * 5
        avisadores.append({"linha": i, "circuito": _txt(row[0]), "seq": int(row[1] or 0), "tag": _txt(row[2]),
                           "local": _txt(row[3]), "modelo": _txt(row[4]) or TIPOS["AV"][1]})

    saidas_modulo = []
    if "SaidasModulo" in wb.sheetnames:
        for i, row in enumerate(_linhas(wb["SaidasModulo"]), 2):
            row = list(row) + [None] * 3
            saidas_modulo.append({"linha": i, "tag": _txt(row[0]), "funcao": _txt(row[1]),
                                  "zonas_alarme": _lista(row[2])})

    regras = {}
    if "RegrasCausaEfeito" in wb.sheetnames:
        ws = wb["RegrasCausaEfeito"]
        cab = [_txt(c) for c in next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
        eventos_cols = [c for c in cab[1:] if c]
        for row in _linhas(ws):
            funcao = _txt(row[0])
            regras[funcao] = {eventos_cols[j] for j, v in enumerate(row[1:1 + len(eventos_cols)])
                              if _txt(v).upper() in ("X", "SIM", "1")}
    if not regras:
        regras = {f: set(evs) for f, evs in REGRAS_CAUSA_EFEITO_PADRAO.items()}

    manual = {}
    if "CausaEfeitoManual" in wb.sheetnames:
        for row in _linhas(wb["CausaEfeitoManual"]):
            row = list(row) + [None] * 3
            entrada, saida, valor = _txt(row[0]), _txt(row[1]), _txt(row[2]).upper() in ("SIM", "X", "1")
            manual[(entrada, saida)] = valor

    return {"projeto": proj, "locais": locais, "zonas_alarme": zonas_alarme, "slc": slc,
            "circuitos": circuitos, "avisadores": avisadores, "saidas_modulo": saidas_modulo,
            "regras_ce": regras, "manual_ce": manual, "ce": {"entradas": [], "saidas": [], "marcas": {}}}


def _grupos_por_zona_deteccao(d):
    """{zona_deteccao: [(codigo_local, dict_local), ...]} — só locais com zona preenchida."""
    grupos = {}
    for cod, loc in d["locais"].items():
        zona = loc.get("zona_deteccao", "")
        if zona:
            grupos.setdefault(zona, []).append((cod, loc))
    return grupos


def _validar_locais_e_zonas(d, validos, erros, avisos):
    """Isolador (6a), zona de detecção (6b), zona de alarme (6c) e zona exclusiva (6d) — ver
    `normas.py` pros limites e a fonte de cada um. `validos` já vem ordenado por (laço,
    sequência), com tag/endereço finais atribuídos (chamar depois de atribuir_enderecos_e_tags).
    Neste pacote todo laço é desenhado em classe A (gerador.desenhar_laco já fixa isso no
    título da folha), então a regra de isolador por transição de zona do item 6a ("Classe A:
    isolador em cada transição de zona") vale sempre aqui, sem precisar checar uma config de
    classe por laço (que este pacote standalone não tem - só o módulo Circuitos SDAI do Calc 54
    tem essa config, e aplica a mesma regra lá se o laço for classe A)."""
    por_laco = {}
    for x in validos:
        por_laco.setdefault(x["laco"], []).append(x)

    for laco, itens in por_laco.items():
        if not itens:
            continue
        if itens[0]["tipo"] != "ISO":
            erros.append(f"Laço {laco}: falta isolador no início do laço (antes do 1º dispositivo) "
                         f"— regra: cada local precisa de isolador na entrada e na saída ({FONTE_NORMAS}).")
        if itens[-1]["tipo"] != "ISO":
            erros.append(f"Laço {laco}: falta isolador no fim do laço (depois do último dispositivo, "
                         f"antes do retorno) — regra: cada local precisa de isolador na entrada e na "
                         f"saída ({FONTE_NORMAS}).")
        for i in range(1, len(itens)):
            anterior, atual = itens[i - 1], itens[i]
            if atual["local"] != anterior["local"] and atual["tipo"] != "ISO":
                erros.append(f"SLC linha {atual['linha']}: falta isolador na troca de local "
                             f"('{anterior['local']}' para '{atual['local']}') — regra: um isolador em "
                             f"cada troca de local, valendo como saída de um e entrada do outro "
                             f"({FONTE_NORMAS}).")
        # Zona de detecção contígua no cabo (proxy de "um curto não afeta mais de uma zona" —
        # checa só a ordem dos dispositivos, não modela falha elétrica de verdade).
        zonas_vistas, zona_atual = {}, None
        for item_ in itens:
            if item_["tipo"] == "ISO":
                continue
            zona = d["locais"].get(item_["local"], {}).get("zona_deteccao", "")
            if zona != zona_atual:
                if zona and zona in zonas_vistas:
                    erros.append(f"SLC linha {item_['linha']}: zona de detecção '{zona}' volta a aparecer "
                                 f"depois de outra zona no meio (não fica contígua no cabo) — regra: "
                                 f"Classe A precisa de isolador em cada transição de zona, pra um curto não "
                                 f"afetar mais de uma zona ({FONTE_NORMAS}).")
                zonas_vistas[zona] = item_["linha"]
                zona_atual = zona

    # zona de detecção: limites agregados por todos os locais que compartilham a zona (6b) e
    # containment numa única zona de alarme (6c) — ver normas.py.
    por_zona = _grupos_por_zona_deteccao(d)
    contagem_deteccao = {}
    for x in validos:
        if x["tipo"] in ("DF", "DT", "AM"):
            zona = d["locais"].get(x["local"], {}).get("zona_deteccao", "")
            if zona:
                contagem_deteccao[zona] = contagem_deteccao.get(zona, 0) + 1
    for zona, locais_da_zona in por_zona.items():
        codigos = [cod for cod, _ in locais_da_zona]
        faltando = [cod for cod, loc in locais_da_zona
                    if loc["area_m2"] is None or loc["maior_dimensao_m"] is None or not loc["pavimento"]]
        if faltando:
            avisos.append(f"Zona de detecção '{zona}' (locais {', '.join(codigos)}): área, maior dimensão "
                          f"ou pavimento em branco em {', '.join(faltando)} — não dá pra conferir os limites "
                          f"da zona sem esse dado ({FONTE_NORMAS}).")
        area_total = sum(loc["area_m2"] or 0 for _, loc in locais_da_zona)
        if area_total > ZONA_DETECCAO_AREA_MAX_M2:
            erros.append(f"Zona de detecção '{zona}' (locais {', '.join(codigos)}): área total "
                        f"{area_total:.1f} m² acima do limite de {ZONA_DETECCAO_AREA_MAX_M2:.0f} m² "
                        f"({FONTE_NORMAS}).")
        dim_max = max((loc["maior_dimensao_m"] or 0 for _, loc in locais_da_zona), default=0)
        if dim_max > ZONA_DETECCAO_DIMENSAO_MAX_M:
            erros.append(f"Zona de detecção '{zona}' (locais {', '.join(codigos)}): maior dimensão "
                        f"{dim_max:.1f} m acima do limite de {ZONA_DETECCAO_DIMENSAO_MAX_M:.0f} m "
                        f"({FONTE_NORMAS}).")
        pavimentos = {loc["pavimento"] for _, loc in locais_da_zona if loc["pavimento"]}
        if len(pavimentos) > 1:
            erros.append(f"Zona de detecção '{zona}' (locais {', '.join(codigos)}): abrange mais de um "
                        f"pavimento ({', '.join(sorted(pavimentos))}) — regra: zona de detecção só num "
                        f"pavimento ({FONTE_NORMAS}).")
        n_disp = contagem_deteccao.get(zona, 0)
        if n_disp > ZONA_DETECCAO_DISPOSITIVOS_MAX:
            erros.append(f"Zona de detecção '{zona}' (locais {', '.join(codigos)}): {n_disp} dispositivos "
                        f"de detecção (detectores + acionadores) acima do limite de "
                        f"{ZONA_DETECCAO_DISPOSITIVOS_MAX} ({FONTE_NORMAS}).")
        zonas_alarme_da_zona = {loc["zona_alarme"] for _, loc in locais_da_zona if loc["zona_alarme"]}
        if len(zonas_alarme_da_zona) > 1:
            erros.append(f"Zona de detecção '{zona}' (locais {', '.join(codigos)}): aparece em mais de uma "
                        f"zona de alarme ({', '.join(sorted(zonas_alarme_da_zona))}) — regra: uma zona de "
                        f"detecção fica contida numa única zona de alarme ({FONTE_NORMAS}).")

    # zona de detecção exclusiva (6d) — heurístico por palavra-chave, só AVISO (ver normas.py).
    for zona, locais_da_zona in por_zona.items():
        codigos = {cod for cod, _ in locais_da_zona}
        dispositivos_da_zona = [x for x in validos if x["local"] in codigos and x["tipo"] != "ISO"]
        if len(dispositivos_da_zona) < 2:
            continue
        marcados, outros = [], []
        for x in dispositivos_da_zona:
            loc = d["locais"].get(x["local"], {})
            texto = f"{x.get('campo_desc', '')} {loc.get('linha1', '')} {loc.get('linha2', '')}".lower()
            if any(p in texto for p in PALAVRAS_ZONA_EXCLUSIVA):
                marcados.append(x)
            else:
                outros.append(x)
        if marcados and outros:
            tags = ", ".join(x["tag"] or x["tipo"] for x in marcados)
            avisos.append(f"Zona de detecção '{zona}': parece misturar detecção de uso exclusivo "
                          f"({tags}) com outros dispositivos na mesma zona — regra: zona de detecção "
                          f"exclusiva pra chave de fluxo/VGA, válvula de dilúvio/pressostato, detector "
                          f"de duto, caixa de escada e área com supressão ({FONTE_NORMAS}). Checagem por "
                          f"palavra-chave na descrição do equipamento/local — conferir manualmente.")


def calcular_causa_efeito(d, validos, erros, avisos):
    """Monta e calcula a matriz de causa e efeito a partir dos dados (item 8) — substitui a
    aba CausaEfeito manual. Preenche `d["ce"] = {"entradas", "saidas", "marcas"}`:
    - entradas: uma por zona de detecção com DF/DT/AM (evento fixo "Alarme") + uma por
      dispositivo MM (evento escolhido na planilha, coluna "Evento (MM)" da aba SLC).
    - saidas: um circuito NAC por linha da aba Circuitos (função + zonas de alarme dela) +
      um por linha da aba SaidasModulo (MR/MC usado como saída) + os 3 relés fixos da central
      (ALARM/TROUBLE/SUPERVISORY - valem pra qualquer zona de alarme, não só uma).
    - marcas[(i,j)] = {"valor": bool, "manual": bool} - True automático quando a regra da
      função bate com o evento da entrada E a zona de alarme da entrada está entre as da
      saída (relé fixo sempre bate); `d["manual_ce"]` (aba CausaEfeitoManual) sobrepõe o
      valor automático e marca "manual": True, sem recalcular (ver gerador.desenhar_ce, "*")."""
    # alias tag informada (planilha) -> tag calculada, pra SaidasModulo/CausaEfeitoManual poderem
    # referenciar um MM/MR/MC pela tag que o usuário digitou OU pela calculada (mesmo padrão já
    # usado pra resolver a origem de um circuito NAC de módulo, mais acima nesta função).
    alias_tag = {}
    for x in validos:
        if x["tipo"] in ("MM", "MR", "MC"):
            alias_tag[x["tag"].upper()] = x["tag"]
            if x.get("tag_informada"):
                alias_tag.setdefault(x["tag_informada"].upper(), x["tag"])

    entradas = []
    por_zona = _grupos_por_zona_deteccao(d)
    for zona, locais_da_zona in sorted(por_zona.items()):
        tem_deteccao = any(x["tipo"] in ("DF", "DT", "AM") for x in validos if x["local"] in
                           {cod for cod, _ in locais_da_zona})
        if not tem_deteccao:
            continue
        zonas_alarme_zona = {loc["zona_alarme"] for _, loc in locais_da_zona if loc["zona_alarme"]}
        entradas.append({"chave": f"zona:{zona}", "rotulo": f"Zona de detecção {zona} (detectores/acionadores)",
                         "evento": "Alarme", "zona_alarme": next(iter(zonas_alarme_zona), "")})
    for x in validos:
        if x["tipo"] != "MM":
            continue
        x["evento"] = x.get("evento") or EVENTO_PADRAO_MM
        if x["evento"] not in EVENTOS_MM:
            erros.append(f"SLC linha {x['linha']}: evento '{x['evento']}' inválido para {x['tag']} "
                         f"(use um de: {', '.join(EVENTOS_MM)}).")
            continue
        rotulo_equip = f" - {x['campo_cod'] or x['campo_desc']}" if (x["campo_cod"] or x["campo_desc"]) else ""
        entradas.append({"chave": f"mm:{x['tag']}", "rotulo": f"{x['tag']}{rotulo_equip}",
                         "evento": x["evento"], "zona_alarme": d["locais"].get(x["local"], {}).get("zona_alarme", "")})

    saidas = []
    zonas_alarme_cadastradas = set(d["zonas_alarme"])
    for c in d["circuitos"]:
        ref = f"Circuitos linha {c['linha']}"
        funcao = c.get("funcao", "")
        zonas_c = c.get("zonas_alarme", [])
        if funcao and funcao not in FUNCOES_NAC:
            erros.append(f"{ref}: função '{funcao}' inválida pra NAC (use um de: {', '.join(FUNCOES_NAC)}).")
        for za in zonas_c:
            if za not in zonas_alarme_cadastradas:
                erros.append(f"{ref}: zona de alarme '{za}' usada na saída mas não cadastrada na aba ZonasAlarme.")
        if funcao:
            saidas.append({"chave": f"nac:{c['circuito']}", "rotulo": c["circuito"], "funcao": funcao,
                          "zonas_alarme": zonas_c})
    for sm in d.get("saidas_modulo", []):
        ref = f"SaidasModulo linha {sm['linha']}"
        tag = alias_tag.get(sm["tag"].upper())
        if not tag:
            erros.append(f"{ref}: tag '{sm['tag']}' não é um módulo MR/MC do laço.")
            continue
        if not sm["funcao"]:
            erros.append(f"{ref}: módulo {tag} configurado como saída sem função selecionada.")
            continue
        if sm["funcao"] not in FUNCOES_MODULO:
            erros.append(f"{ref}: função '{sm['funcao']}' inválida (use um de: {', '.join(FUNCOES_MODULO)}).")
            continue
        for za in sm["zonas_alarme"]:
            if za not in zonas_alarme_cadastradas:
                erros.append(f"{ref}: zona de alarme '{za}' usada na saída mas não cadastrada na aba ZonasAlarme.")
        saidas.append({"chave": f"mod:{tag}", "rotulo": tag, "funcao": sm["funcao"],
                      "zonas_alarme": sm["zonas_alarme"]})
    for rele, funcao in RELES_CENTRAL_FUNCAO.items():
        saidas.append({"chave": f"rele:{rele}", "rotulo": f"Relé {rele} (central)", "funcao": funcao,
                      "zonas_alarme": None})

    def _resolver_chave(k):
        # "mm:MR-12"/"mod:MR-18" com a tag informada na planilha -> mesma chave com a tag
        # calculada (única forma usada em entradas/saidas); "zona:X"/"nac:X"/"rele:X" não têm
        # alias (zona, circuito e relé já são o próprio identificador, sem numeração automática).
        prefixo, _, resto = k.partition(":")
        if prefixo in ("mm", "mod") and resto.upper() in alias_tag:
            return f"{prefixo}:{alias_tag[resto.upper()]}"
        return k

    regras = d.get("regras_ce") or {f: set(evs) for f, evs in REGRAS_CAUSA_EFEITO_PADRAO.items()}
    manual = {(_resolver_chave(e), _resolver_chave(s)): v for (e, s), v in d.get("manual_ce", {}).items()}
    marcas = {}
    for i, ent in enumerate(entradas):
        for j, sai in enumerate(saidas):
            automatico = ent["evento"] in regras.get(sai["funcao"], set())
            if automatico and sai["zonas_alarme"] is not None:
                automatico = bool(ent["zona_alarme"]) and ent["zona_alarme"] in sai["zonas_alarme"]
            chave_manual = (ent["chave"], sai["chave"])
            if chave_manual in manual:
                marcas[(i, j)] = {"valor": manual[chave_manual], "manual": True}
            elif automatico:
                marcas[(i, j)] = {"valor": True, "manual": False}

    d["ce"] = {"entradas": entradas, "saidas": saidas, "marcas": marcas}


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

    tag_painel = d["projeto"].get("tag_painel", "") or ""
    if " " in tag_painel:
        erros.append(f"Tag do painel '{tag_painel}': não pode ter espaços.")
    if len(tag_painel) > 12:
        erros.append(f"Tag do painel '{tag_painel}': máximo 12 caracteres.")

    locais_cadastrados = set(d["locais"])
    for grupo, prefixo in ((d["slc"], "SLC"), (d["circuitos"], "Circuitos"), (d["avisadores"], "Avisadores")):
        for x in grupo:
            if x["local"] in locais_cadastrados:
                continue
            if x["local"]:
                erros.append(f"{prefixo} linha {x['linha']}: local '{x['local']}' usado mas não cadastrado na aba Locais.")
            else:
                erros.append(f"{prefixo} linha {x['linha']}: sem local selecionado.")

    zonas_alarme_cadastradas = set(d["zonas_alarme"])
    for cod, loc in d["locais"].items():
        za = loc["zona_alarme"]
        if za and za not in zonas_alarme_cadastradas:
            erros.append(f"Local '{cod}': zona de alarme '{za}' usada mas não cadastrada na aba ZonasAlarme.")

    vistos_seq = set()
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
        if x["campo_cod"] and x["tipo"] not in ("MM", "MR", "MC"):
            avisos.append(f"{ref}: equipamento conectado ignorado em {x['tipo']} ({x['tag']}).")
            x["campo_cod"] = ""
        if len(x["campo_cod"]) > 12:
            erros.append(f"{ref}: TAG do equipamento conectado '{x['campo_cod']}': máximo 12 caracteres.")
        if len(x["campo_desc"]) > 30:
            erros.append(f"{ref}: descrição do equipamento conectado '{x['campo_desc']}': máximo 30 caracteres.")

    # endereço e tag automáticos: calculados pela posição (Sequência) dentro de cada laço.
    # O que vier digitado nas colunas Endereço/Tag é só informativo, exceto em linha com
    # "Endereço fixado?" marcado (ampliação de sistema existente - catalogo.atribuir_enderecos_e_tags).
    validos = sorted((x for x in d["slc"] if x["tipo"] in TIPOS and x["tipo"] != "AV"),
                      key=lambda x: (x["laco"], x["seq"]))
    entrada = []
    for x in validos:
        numero = None
        if x["endereco_fixado"]:
            try:
                numero = int(x["num"])
            except (TypeError, ValueError):
                erros.append(f"SLC linha {x['linha']}: endereço fixado sem número informado para "
                             f"{x['tag'] or x['tipo']}.")
        entrada.append({"id": f"SLC linha {x['linha']}", "laco": x["laco"], "tipo": x["tipo"],
                         "endereco_fixado": x["endereco_fixado"], "numero_endereco": numero})
    atribuidos, erros_end = atribuir_enderecos_e_tags(pf, entrada)
    erros += erros_end
    for x, a in zip(validos, atribuidos):
        tag_informada, num_informado = x["tag"], x["num"]
        x["tag_informada"] = tag_informada
        x["numero_endereco"] = a["numero_endereco"]
        x["end"] = a["endereco"]
        x["tag"] = a["tag"]
        if not x["endereco_fixado"]:
            if tag_informada and tag_informada != x["tag"]:
                avisos.append(f"SLC linha {x['linha']}: tag '{tag_informada}' informada difere da calculada "
                               f"'{x['tag']}'; usando a calculada.")
            if x["tipo"] != "ISO" and num_informado not in (None, ""):
                try:
                    diferente = int(num_informado) != x["numero_endereco"]
                except (TypeError, ValueError):
                    diferente = True
                if diferente:
                    avisos.append(f"SLC linha {x['linha']}: endereço '{num_informado}' informado difere do "
                                   f"calculado '{x['numero_endereco']}'; usando o calculado.")

    _validar_locais_e_zonas(d, validos, erros, avisos)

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
            mod = next((x for x in d["slc"]
                        if c["origem"] in (x["tag"].upper(), (x.get("tag_informada") or "").upper())), None)
            if not mod:
                erros.append(f"{ref}: origem '{c['origem']}' não é NAC da central nem tag de módulo do laço.")
            elif mod["tipo"] != "MC":
                erros.append(f"{ref}: origem {mod['tag']} é {mod['tipo']}; só módulo de controle (MC) alimenta NAC.")
            else:
                c["origem_tag"] = mod["tag"]
            c["elr"] = c["elr"] or ELR_MODULO
    for a in d["avisadores"]:
        if a["circuito"] not in circ_nomes:
            erros.append(f"Avisadores linha {a['linha']}: circuito '{a['circuito']}' não cadastrado em Circuitos.")
    for c in d["circuitos"]:
        if not any(a["circuito"] == c["circuito"] for a in d["avisadores"]):
            avisos.append(f"Circuito {c['circuito']} sem avisadores.")
    d["avisadores"].sort(key=lambda a: (a["circuito"], a["seq"]))
    atribuidos_av = atribuir_tags_avisadores(d["avisadores"])
    for a, at in zip(d["avisadores"], atribuidos_av):
        tag_informada = a["tag"]
        a["tag"] = at["tag"]
        if tag_informada and tag_informada != a["tag"]:
            avisos.append(f"Avisadores linha {a['linha']}: tag '{tag_informada}' informada difere da calculada "
                           f"'{a['tag']}'; usando a calculada.")
    if not d["slc"]:
        erros.append("Nenhum dispositivo na aba SLC.")
    for x in d["slc"]:
        x.setdefault("end", "-")
    calcular_causa_efeito(d, validos, erros, avisos)
    return erros, avisos
