"""
Cálculos elétricos dos circuitos de um SDAI (Sistema de Detecção e Alarme de
Incêndio): resistência do laço SLC e queda de tensão do circuito NAC.

Método e critérios conforme especificado pelo engenheiro responsável
(Rafael Castro, PREVENT) em 2026-12-16, a partir do memorial descritivo SDAI
da casa e dos manuais NOTIFIER NFS-320/AFP-100/SLC:
- NAC: método ponto a ponto (cada trecho carrega a soma das correntes dos
  avisadores a partir dali até o fim do circuito); fator 2 cobre ida e volta;
  sem derivação (o memorial proíbe T-tap em circuito de alarme). Dois
  critérios de aprovação, prevalece o mais restritivo: (a) queda ≤ 10% da
  tensão NOMINAL (24 V → 2,4 V) — critério do memorial; (b) tensão remanescente
  no avisador mais distante ≥ tensão mínima da folha de dados, partindo de
  85% da tensão nominal (NFPA 72 10.3.5 / orientação HCAI — bateria
  descarregada). Corrente de cada avisador = corrente na tensão mínima de
  operação (folha de dados), não a nominal.
- SLC: resistência total do laço. Classe B calculada por RAMAL (T-tap
  permitido pela central), limite do painel ao dispositivo mais distante de
  cada ramal. Classe A soma ida + retorno como dois percursos físicos
  distintos (o memorial exige separação ≥ 0,30 m vertical / ≥ 1,20 m
  horizontal entre eles — nunca assumir que o retorno segue o mesmo
  comprimento da ida). Limites de fábrica (NFS-320, Style 4/6/7): 50 Ω por
  laço/ramal, 3.810 m (12.500 pés) de comprimento, 0,5 µF de capacitância
  total — todos editáveis, pois dependem do cabo e da central realmente
  usados no projeto.

Reaproveita a mesma tabela de resistividade de condutor
(`tab_resistividade_condutor.json`) já usada pelo módulo de cabos, via
`core.tabelas_normativas.resistencia_secao` — nunca cria uma tabela paralela.
"""
from dataclasses import dataclass, field

from .eletrica import fmt
from .memoria import MemoriaCalculo
from .tabelas_normativas import resistencia_secao

# NFPA 72 10.3.5 / orientação HCAI PIN-63: tensão de partida = 85% da nominal
# (bateria descarregada no pior caso), independente da tensão nominal adotada.
FATOR_TENSAO_MINIMA_PARTIDA = 0.85


# --------------------------------------------------------------------------- NAC
@dataclass
class AvisadorNac:
    tag: str
    distancia_anterior_m: float          # do avisador anterior (ou do painel/MC, se o 1º da sequência)
    corrente_alarme_a: float             # na tensão MÍNIMA de operação (folha de dados), não a nominal
    tensao_minima_dispositivo_v: float = 16.0   # [VERIFICAR] padrão da folha de dados; HCAI cita 16,0 V como típico


@dataclass
class ResultadoTrechoNac:
    tag: str
    distancia_m: float
    corrente_a: float            # soma das correntes deste avisador em diante
    resistencia_trecho_ohm: float
    queda_trecho_v: float
    queda_acumulada_v: float
    tensao_remanescente_v: float


@dataclass
class ResultadoNac:
    trechos: list[ResultadoTrechoNac] = field(default_factory=list)
    corrente_total_a: float = 0.0
    resistencia_total_ohm: float = 0.0
    queda_total_v: float = 0.0
    queda_total_pct: float = 0.0                  # sobre a tensão nominal (critério do memorial)
    queda_admissivel_pct: float = 10.0
    atende_queda_memorial: bool = True
    tensao_remanescente_minima_v: float = 0.0      # no avisador mais distante
    dispositivo_tensao_critica: str | None = None
    atende_tensao_nfpa: bool = True
    atende_corrente_central: bool | None = None    # None = limite não informado
    atende_resistencia_central: bool | None = None


def calcular_nac(
    avisadores: list[AvisadorNac],
    *,
    secao_mm2: float,
    tab_resistividade: list[dict],
    tensao_nominal_v: float = 24.0,
    queda_admissivel_pct: float = 10.0,
    corrente_max_central_a: float | None = None,
    resistencia_max_central_ohm: float | None = None,
) -> tuple[ResultadoNac, MemoriaCalculo]:
    """Queda de tensão do circuito NAC pelo método ponto a ponto, na ordem em
    que os avisadores aparecem em `avisadores` (do painel/MC para o mais
    distante). Classe B sem derivação, conforme o memorial."""
    mem = MemoriaCalculo()
    r_condutor = resistencia_secao(tab_resistividade, secao_mm2)
    if r_condutor is None:
        raise ValueError(f"Seção {secao_mm2} mm² não encontrada na tabela de resistividade de condutor.")

    tensao_partida_v = tensao_nominal_v * FATOR_TENSAO_MINIMA_PARTIDA
    corrente_total = sum(a.corrente_alarme_a for a in avisadores)

    mem.registrar("1. Dados de entrada", [
        f"{len(avisadores)} avisador(es), seção do condutor {fmt(secao_mm2, 1)} mm² "
        f"(R = {fmt(r_condutor, 3)} Ω/km, tabela de resistividade de condutor).",
        f"Tensão nominal do circuito: {fmt(tensao_nominal_v, 1)} V. "
        f"Tensão de partida (85% — NFPA 72 10.3.5 / HCAI PIN-63, bateria descarregada): {fmt(tensao_partida_v, 1)} V.",
        f"Corrente total do circuito (soma das correntes de alarme, na tensão mínima de operação): "
        f"{fmt(corrente_total, 3)} A.",
        "Método ponto a ponto: cada trecho carrega a soma das correntes de todos os avisadores a partir dele até "
        "o fim do circuito (sem derivação — o memorial proíbe T-tap em circuito de alarme).",
    ])

    resultado = ResultadoNac(queda_admissivel_pct=queda_admissivel_pct, corrente_total_a=corrente_total)
    linhas_trechos = []
    queda_acumulada = 0.0
    resistencia_total = 0.0
    for i, av in enumerate(avisadores):
        corrente_trecho = sum(a.corrente_alarme_a for a in avisadores[i:])
        r_trecho = 2 * r_condutor * (av.distancia_anterior_m / 1000)   # fator 2 = ida e volta
        queda_trecho = corrente_trecho * r_trecho
        queda_acumulada += queda_trecho
        resistencia_total += r_trecho
        tensao_remanescente = tensao_partida_v - queda_acumulada
        resultado.trechos.append(ResultadoTrechoNac(
            tag=av.tag, distancia_m=av.distancia_anterior_m, corrente_a=corrente_trecho,
            resistencia_trecho_ohm=r_trecho, queda_trecho_v=queda_trecho,
            queda_acumulada_v=queda_acumulada, tensao_remanescente_v=tensao_remanescente,
        ))
        linhas_trechos.append(
            f"  {av.tag}: {fmt(av.distancia_anterior_m, 1)} m, carrega {fmt(corrente_trecho, 3)} A "
            f"→ R = 2 × {fmt(r_condutor, 3)} × {fmt(av.distancia_anterior_m / 1000, 4)} = {fmt(r_trecho, 4)} Ω "
            f"→ ΔV = {fmt(queda_trecho, 3)} V (acumulada {fmt(queda_acumulada, 3)} V) "
            f"→ V no dispositivo = {fmt(tensao_partida_v, 1)} − {fmt(queda_acumulada, 3)} = {fmt(tensao_remanescente, 3)} V"
        )
    mem.registrar("2. Queda de tensão ponto a ponto", linhas_trechos, f"ΔV total = {fmt(queda_acumulada, 3)} V")

    resultado.resistencia_total_ohm = resistencia_total
    resultado.queda_total_v = queda_acumulada
    resultado.queda_total_pct = (queda_acumulada / tensao_nominal_v * 100) if tensao_nominal_v else 0.0
    resultado.atende_queda_memorial = resultado.queda_total_pct <= queda_admissivel_pct
    mem.registrar("3. Critério 1 — queda ≤ limite do memorial (base: tensão nominal)", [
        f"ΔV% = {fmt(queda_acumulada, 3)} / {fmt(tensao_nominal_v, 1)} × 100 = {fmt(resultado.queda_total_pct, 2)} %.",
        f"Limite do memorial (alarme e comando): {fmt(queda_admissivel_pct, 1)} %.",
    ], f"{'ATENDE' if resultado.atende_queda_memorial else 'NÃO ATENDE'} ({fmt(resultado.queda_total_pct, 2)} % ≤ {fmt(queda_admissivel_pct, 1)} %)")

    pior = min(resultado.trechos, key=lambda t: t.tensao_remanescente_v) if resultado.trechos else None
    linhas_v = []
    if pior:
        av_pior = avisadores[resultado.trechos.index(pior)]
        resultado.tensao_remanescente_minima_v = pior.tensao_remanescente_v
        resultado.dispositivo_tensao_critica = pior.tag
        resultado.atende_tensao_nfpa = pior.tensao_remanescente_v >= av_pior.tensao_minima_dispositivo_v
        linhas_v = [
            f"Avisador mais crítico: {pior.tag}, tensão remanescente {fmt(pior.tensao_remanescente_v, 3)} V.",
            f"Tensão mínima de operação do dispositivo [VERIFICAR folha de dados]: "
            f"{fmt(av_pior.tensao_minima_dispositivo_v, 1)} V.",
        ]
    mem.registrar("4. Critério 2 — tensão mínima NFPA 72 (partida 85%)", linhas_v,
                  f"{'ATENDE' if resultado.atende_tensao_nfpa else 'NÃO ATENDE'}"
                  f" ({fmt(resultado.tensao_remanescente_minima_v, 3)} V ≥ {fmt(av_pior.tensao_minima_dispositivo_v, 1) if pior else '-'} V)"
                  if pior else "sem avisadores")

    linhas_central = []
    if corrente_max_central_a is not None:
        resultado.atende_corrente_central = corrente_total <= corrente_max_central_a
        linhas_central.append(
            f"Corrente total {fmt(corrente_total, 3)} A ≤ limite da central {fmt(corrente_max_central_a, 2)} A "
            f"[VERIFICAR Tabela 1 do manual]: {'ATENDE' if resultado.atende_corrente_central else 'NÃO ATENDE'}."
        )
    if resistencia_max_central_ohm is not None:
        resultado.atende_resistencia_central = resistencia_total <= resistencia_max_central_ohm
        linhas_central.append(
            f"Resistência total do fiação {fmt(resistencia_total, 3)} Ω ≤ limite da central "
            f"{fmt(resistencia_max_central_ohm, 1)} Ω [VERIFICAR Tabela 1 do manual]: "
            f"{'ATENDE' if resultado.atende_resistencia_central else 'NÃO ATENDE'}."
        )
    if linhas_central:
        mem.registrar("5. Limites da central (se informados)", linhas_central)

    return resultado, mem


# --------------------------------------------------------------------------- SLC
@dataclass
class DispositivoSlc:
    tag: str
    distancia_anterior_m: float   # do dispositivo anterior NO MESMO RAMAL (ou do painel, se o 1º)
    ramal: str = "principal"      # só relevante em classe B — a central aceita T-tap (derivação)


@dataclass
class ResultadoRamalSlc:
    ramal: str
    distancia_total_m: float
    resistencia_ohm: float
    atende_resistencia: bool | None
    atende_comprimento: bool | None


@dataclass
class ResultadoSlc:
    classe: str = "B"
    ramais: list[ResultadoRamalSlc] = field(default_factory=list)
    distancia_ida_m: float = 0.0
    distancia_retorno_m: float = 0.0
    resistencia_total_ohm: float = 0.0
    capacitancia_total_uf: float | None = None
    resistencia_max_ohm: float | None = None
    atende_resistencia: bool | None = None
    comprimento_max_m: float | None = None
    atende_comprimento: bool | None = None
    capacitancia_max_uf: float | None = None
    atende_capacitancia: bool | None = None


def calcular_slc(
    dispositivos: list[DispositivoSlc],
    *,
    classe: str,
    secao_mm2: float,
    tab_resistividade: list[dict],
    distancia_retorno_m: float | None = None,     # só classe A — padrão = soma da ida, mas editável
    resistencia_max_ohm: float | None = 50.0,     # [VERIFICAR] padrão NFS-320 Style 4/6/7 (manual SLC)
    comprimento_max_m: float | None = 3810.0,     # [VERIFICAR] padrão NFS-320 (12.500 pés)
    capacitancia_pf_m: float | None = None,       # do cabo, se o fabricante informar — opcional
    capacitancia_max_uf: float | None = 0.5,      # [VERIFICAR] padrão NFS-320
) -> tuple[ResultadoSlc, MemoriaCalculo]:
    """Resistência total do laço SLC. Classe B: por ramal (T-tap permitido),
    limite do painel ao dispositivo mais distante de cada ramal. Classe A:
    ida + retorno como percursos físicos distintos (nunca assume
    retorno == ida — o memorial exige separação física entre eles)."""
    mem = MemoriaCalculo()
    r_condutor = resistencia_secao(tab_resistividade, secao_mm2)
    if r_condutor is None:
        raise ValueError(f"Seção {secao_mm2} mm² não encontrada na tabela de resistividade de condutor.")

    resultado = ResultadoSlc(classe=classe.upper(), resistencia_max_ohm=resistencia_max_ohm,
                              comprimento_max_m=comprimento_max_m, capacitancia_max_uf=capacitancia_max_uf)
    mem.registrar("1. Dados de entrada", [
        f"{len(dispositivos)} dispositivo(s), classe {classe.upper()}, seção do condutor {fmt(secao_mm2, 1)} mm² "
        f"(R = {fmt(r_condutor, 3)} Ω/km, tabela de resistividade de condutor; fabricante especifica par trançado "
        f"12-18 AWG sem blindagem — confirmar bitola equivalente).",
    ])

    if classe.upper() == "B":
        por_ramal: dict[str, float] = {}
        for d in dispositivos:
            por_ramal[d.ramal] = por_ramal.get(d.ramal, 0.0) + d.distancia_anterior_m
        linhas = ["Classe B — T-tap permitido pela central: resistência calculada por ramal, "
                  "limite do painel ao dispositivo mais distante de cada ramal."]
        distancia_total_geral = 0.0
        pior_resistencia = 0.0
        pior_distancia = 0.0
        for ramal, dist in sorted(por_ramal.items()):
            r_ramal = 2 * r_condutor * (dist / 1000)   # fator 2 = ida e volta
            atende_r = (r_ramal <= resistencia_max_ohm) if resistencia_max_ohm is not None else None
            atende_c = (dist <= comprimento_max_m) if comprimento_max_m is not None else None
            resultado.ramais.append(ResultadoRamalSlc(ramal, dist, r_ramal, atende_r, atende_c))
            linhas.append(
                f"  Ramal '{ramal}': {fmt(dist, 1)} m → R = 2 × {fmt(r_condutor, 3)} × {fmt(dist / 1000, 4)} = "
                f"{fmt(r_ramal, 3)} Ω"
                + (f" → {'ATENDE' if atende_r else 'NÃO ATENDE'} limite {fmt(resistencia_max_ohm, 1)} Ω" if atende_r is not None else "")
            )
            distancia_total_geral += dist
            if r_ramal > pior_resistencia:
                pior_resistencia = r_ramal
                pior_distancia = dist
        resultado.distancia_ida_m = distancia_total_geral
        resultado.resistencia_total_ohm = pior_resistencia
        resultado.atende_resistencia = all(r.atende_resistencia for r in resultado.ramais if r.atende_resistencia is not None) if resultado.ramais else None
        resultado.atende_comprimento = all(r.atende_comprimento for r in resultado.ramais if r.atende_comprimento is not None) if resultado.ramais else None
        mem.registrar("2. Resistência por ramal", linhas,
                      f"Pior caso: {fmt(pior_resistencia, 3)} Ω em {fmt(pior_distancia, 1)} m")
    else:
        distancia_ida = sum(d.distancia_anterior_m for d in dispositivos)
        distancia_retorno = distancia_retorno_m if distancia_retorno_m is not None else distancia_ida
        resultado.distancia_ida_m = distancia_ida
        resultado.distancia_retorno_m = distancia_retorno
        r_total = 2 * r_condutor * ((distancia_ida + distancia_retorno) / 1000)   # fator 2 = ida e volta de cada percurso
        resultado.resistencia_total_ohm = r_total
        resultado.atende_resistencia = (r_total <= resistencia_max_ohm) if resistencia_max_ohm is not None else None
        comprimento_percorrido = distancia_ida + distancia_retorno
        resultado.atende_comprimento = (comprimento_percorrido <= comprimento_max_m) if comprimento_max_m is not None else None
        mem.registrar("2. Resistência do laço (ida + retorno)", [
            f"Classe A — ida e retorno são percursos físicos distintos (o memorial exige separação ≥ 0,30 m "
            "vertical / ≥ 1,20 m horizontal entre eles): não se assume retorno = ida.",
            f"Distância de ida (soma dos trechos até o último dispositivo): {fmt(distancia_ida, 1)} m.",
            f"Distância de retorno (até o painel)"
            + (" [padrão = ida, ajuste se o cabo de retorno seguir outro caminho]" if distancia_retorno_m is None else "")
            + f": {fmt(distancia_retorno, 1)} m.",
            f"R = 2 × {fmt(r_condutor, 3)} × ({fmt(distancia_ida, 1)} + {fmt(distancia_retorno, 1)}) / 1000 = {fmt(r_total, 3)} Ω.",
        ], f"{fmt(r_total, 3)} Ω" + (f" ({'ATENDE' if resultado.atende_resistencia else 'NÃO ATENDE'} limite {fmt(resistencia_max_ohm, 1)} Ω)" if resultado.atende_resistencia is not None else ""))

    if capacitancia_pf_m is not None:
        comprimento_total = resultado.distancia_ida_m + resultado.distancia_retorno_m
        capacitancia_uf = capacitancia_pf_m * comprimento_total / 1_000_000
        resultado.capacitancia_total_uf = capacitancia_uf
        resultado.atende_capacitancia = (capacitancia_uf <= capacitancia_max_uf) if capacitancia_max_uf is not None else None
        mem.registrar("3. Capacitância total (opcional, se informada pelo cabo)", [
            f"C = {fmt(capacitancia_pf_m, 1)} pF/m × {fmt(comprimento_total, 1)} m = {fmt(capacitancia_uf, 4)} µF.",
            f"Limite [VERIFICAR fabricante]: {fmt(capacitancia_max_uf, 2)} µF." if capacitancia_max_uf is not None else "Sem limite informado.",
        ], f"{'ATENDE' if resultado.atende_capacitancia else 'NÃO ATENDE'}" if resultado.atende_capacitancia is not None else "-")

    return resultado, mem
