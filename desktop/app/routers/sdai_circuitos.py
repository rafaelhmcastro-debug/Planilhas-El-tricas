"""
Router do módulo "Circuitos SDAI": cadastro de áreas, dispositivos do laço
SLC e circuitos NAC/avisadores por projeto, cálculo de impedância do laço
SLC e queda de tensão do NAC (`core.sdai_eletrica`), importação/exportação da
planilha do gerador de diagrama (`app.sdai_diagrama`) e geração do diagrama
trifilar (.dxf/.pdf).

Decisão de projeto (mesma do módulo memorial_sdai — não há "pasta do
projeto" em lugar algum do código): toda geração de arquivo (planilha,
diagrama) devolve o arquivo como download do navegador.
"""
import json
import re
import sys
import tempfile
import uuid
from pathlib import Path

import openpyxl
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from .. import models
from ..database import get_db
from ..sdai_diagrama import catalogo as sdai_catalogo
from ..sdai_diagrama import dados as sdai_dados
from ..sdai_diagrama import gerar_projeto
from ..sdai_circuitos import schemas
from ..sdai_circuitos.modelos import (
    SdaiArea, SdaiAvisador, SdaiCausaEfeito, SdaiCircuito, SdaiDiagrama, SdaiLacoConfig,
    SdaiRevisao, SdaiSlcDispositivo,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import sdai_eletrica  # noqa: E402

XLSX_MEDIA = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
DXF_MEDIA = "application/dxf"
PDF_MEDIA = "application/pdf"

router = APIRouter(tags=["sdai_circuitos"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_projeto(db, projeto_id):
    projeto = db.get(models.Projeto, projeto_id)
    if not projeto:
        raise HTTPException(404, "Projeto não encontrado.")
    return projeto


def _get_diagrama(db, projeto_id, diagrama_id) -> SdaiDiagrama:
    diagrama = (
        db.query(SdaiDiagrama)
        .options(
            joinedload(SdaiDiagrama.revisoes), joinedload(SdaiDiagrama.areas),
            joinedload(SdaiDiagrama.lacos), joinedload(SdaiDiagrama.dispositivos_slc),
            joinedload(SdaiDiagrama.circuitos).joinedload(SdaiCircuito.avisadores),
            joinedload(SdaiDiagrama.causa_efeito),
        )
        .filter(SdaiDiagrama.id == diagrama_id)
        .first()
    )
    if not diagrama or diagrama.projeto_id != projeto_id:
        raise HTTPException(404, "Diagrama de circuitos SDAI não encontrado.")
    return diagrama


def _nome_arquivo_sanitizado(texto: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "_", (texto or "").strip()) or "sem_numero"


def _nome_diagrama(diagrama: SdaiDiagrama) -> str:
    base = diagrama.documento or f"{diagrama.num_tipo}-{diagrama.num_discip}-{diagrama.num_projeto}-{diagrama.num_seq}"
    return f"Diagrama_trifilar_SDAI_{_nome_arquivo_sanitizado(base)}"


def _tab_resistividade_dict(db: Session) -> list[dict]:
    return [{"secao_mm2": r.secao_mm2, "resistencia_ohm_km": r.resistencia_ohm_km}
            for r in db.query(models.TabResistividadeCondutor).all()]


def _causa_efeito_dados(diagrama: SdaiDiagrama) -> dict:
    if not diagrama.causa_efeito:
        return {"entradas": [], "saidas": [], "marcas": {}}
    try:
        return json.loads(diagrama.causa_efeito.dados or "{}") or {"entradas": [], "saidas": [], "marcas": {}}
    except json.JSONDecodeError:
        return {"entradas": [], "saidas": [], "marcas": {}}


def _causa_efeito_obj(diagrama: SdaiDiagrama) -> schemas.CausaEfeitoDados:
    return schemas.CausaEfeitoDados(**_causa_efeito_dados(diagrama))


def _texto_entrada_ce(entrada: schemas.EntradaCausaEfeito, por_id_interno: dict) -> str:
    """Resolve uma entrada da matriz de causa e efeito pro texto plano que a planilha/o gerador
    de diagrama esperam: tag ATUAL do dispositivo (nunca a tag congelada em algum momento) mais o
    rótulo livre, ou só o rótulo livre quando a entrada não referencia um dispositivo."""
    disp = por_id_interno.get(entrada.dispositivo_id) if entrada.dispositivo_id else None
    if disp and entrada.rotulo_livre:
        return f"{disp.tag} - {entrada.rotulo_livre}"
    return disp.tag if disp else entrada.rotulo_livre


def _perfil_endereco(diagrama: SdaiDiagrama) -> dict:
    perfil = sdai_catalogo.PERFIS.get(diagrama.tecnologia)
    if not perfil:
        raise HTTPException(422, f"Tecnologia '{diagrama.tecnologia}': perfil de endereçamento não cadastrado.")
    return perfil


def _mem_passos_out(mem) -> list[dict]:
    return mem.to_dict()["passos"]


# ---------------------------------------------------------------------------
# CRUD do diagrama
# ---------------------------------------------------------------------------

@router.get("/api/projetos/{projeto_id}/sdai-circuitos", response_model=list[schemas.SdaiDiagramaOut])
def listar_diagramas(projeto_id: int, db: Session = Depends(get_db)):
    _get_projeto(db, projeto_id)
    return db.query(SdaiDiagrama).filter(SdaiDiagrama.projeto_id == projeto_id).order_by(SdaiDiagrama.id.desc()).all()


@router.post("/api/projetos/{projeto_id}/sdai-circuitos", response_model=schemas.SdaiDiagramaOut)
def criar_diagrama(projeto_id: int, payload: schemas.SdaiDiagramaIn, db: Session = Depends(get_db)):
    _get_projeto(db, projeto_id)
    diagrama = SdaiDiagrama(projeto_id=projeto_id, **payload.model_dump())
    db.add(diagrama)
    db.commit()
    db.refresh(diagrama)
    return diagrama


@router.get("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}", response_model=schemas.SdaiDiagramaOut)
def obter_diagrama(projeto_id: int, diagrama_id: int, db: Session = Depends(get_db)):
    return _get_diagrama(db, projeto_id, diagrama_id)


@router.put("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}", response_model=schemas.SdaiDiagramaOut)
def atualizar_diagrama(projeto_id: int, diagrama_id: int, payload: schemas.SdaiDiagramaIn, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    for campo, valor in payload.model_dump().items():
        setattr(diagrama, campo, valor)
    db.commit()
    db.refresh(diagrama)
    return diagrama


@router.delete("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}")
def remover_diagrama(projeto_id: int, diagrama_id: int, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    db.delete(diagrama)
    db.commit()
    return {"ok": True}


@router.post("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/duplicar", response_model=schemas.SdaiDiagramaOut)
def duplicar_diagrama(projeto_id: int, diagrama_id: int, payload: schemas.DuplicarDiagramaIn, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    _get_projeto(db, payload.projeto_id_destino)

    campos = schemas.SdaiDiagramaIn.model_fields.keys()
    novo = SdaiDiagrama(projeto_id=payload.projeto_id_destino,
                         **{c: getattr(diagrama, c) for c in campos if c != "situacao"}, situacao="rascunho")
    db.add(novo)
    db.flush()
    for a in diagrama.areas:
        db.add(SdaiArea(diagrama_id=novo.id, codigo=a.codigo, linha1=a.linha1, linha2=a.linha2, ordem=a.ordem))
    for lc in diagrama.lacos:
        db.add(SdaiLacoConfig(diagrama_id=novo.id, laco=lc.laco, tag_painel=lc.tag_painel, classe=lc.classe,
                               secao_mm2=lc.secao_mm2, distancia_retorno_m=lc.distancia_retorno_m,
                               resistencia_max_ohm=lc.resistencia_max_ohm, comprimento_max_m=lc.comprimento_max_m,
                               capacitancia_pf_m=lc.capacitancia_pf_m, capacitancia_max_uf=lc.capacitancia_max_uf))
    # dispositivos ganham uma identidade (id_interno) NOVA no diagrama duplicado; o mapa abaixo
    # permite que os circuitos NAC de módulo copiados a seguir apontem pro dispositivo certo.
    mapa_id_interno = {}
    for d in diagrama.dispositivos_slc:
        novo_id_interno = str(uuid.uuid4())
        mapa_id_interno[d.id_interno] = novo_id_interno
        db.add(SdaiSlcDispositivo(diagrama_id=novo.id, id_interno=novo_id_interno, laco=d.laco,
                                   sequencia=d.sequencia, tipo=d.tipo, numero_endereco=d.numero_endereco,
                                   endereco_fixado=d.endereco_fixado, tag=d.tag, area_codigo=d.area_codigo,
                                   modelo=d.modelo, campo_codigo=d.campo_codigo, campo_descricao=d.campo_descricao,
                                   ramal=d.ramal, distancia_anterior_m=d.distancia_anterior_m, ordem=d.ordem))
    for c in diagrama.circuitos:
        novo_c = SdaiCircuito(diagrama_id=novo.id, nome_circuito=c.nome_circuito, origem=c.origem,
                               origem_dispositivo_id=mapa_id_interno.get(c.origem_dispositivo_id),
                               area_codigo=c.area_codigo, elr=c.elr, classe=c.classe, secao_mm2=c.secao_mm2,
                               tensao_nominal_v=c.tensao_nominal_v, queda_admissivel_pct=c.queda_admissivel_pct,
                               corrente_max_central_a=c.corrente_max_central_a,
                               resistencia_max_central_ohm=c.resistencia_max_central_ohm, ordem=c.ordem)
        db.add(novo_c)
        db.flush()
        for av in c.avisadores:
            db.add(SdaiAvisador(circuito_id=novo_c.id, sequencia=av.sequencia, tag=av.tag, area_codigo=av.area_codigo,
                                 modelo=av.modelo, distancia_anterior_m=av.distancia_anterior_m,
                                 corrente_alarme_a=av.corrente_alarme_a,
                                 tensao_minima_dispositivo_v=av.tensao_minima_dispositivo_v))
    if diagrama.causa_efeito:
        # as entradas podem referenciar dispositivo_id (id_interno) - remapear pros novos ids também.
        dados_ce = _causa_efeito_dados(diagrama)
        for entrada in dados_ce.get("entradas", []):
            if isinstance(entrada, dict) and entrada.get("dispositivo_id") in mapa_id_interno:
                entrada["dispositivo_id"] = mapa_id_interno[entrada["dispositivo_id"]]
        db.add(SdaiCausaEfeito(diagrama_id=novo.id, dados=json.dumps(dados_ce, ensure_ascii=False)))
    db.commit()
    db.refresh(novo)
    return novo


# ---------------------------------------------------------------------------
# Revisões / áreas / laços / dispositivos SLC / circuitos (substituição em lote)
# ---------------------------------------------------------------------------

@router.put("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/revisoes", response_model=list[schemas.SdaiRevisaoOut])
def substituir_revisoes(projeto_id: int, diagrama_id: int, payload: schemas.SubstituirListaRevisoes, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    db.query(SdaiRevisao).filter(SdaiRevisao.diagrama_id == diagrama_id).delete()
    for i, item in enumerate(payload.revisoes):
        dados = item.model_dump()
        dados["ordem"] = i
        db.add(SdaiRevisao(diagrama_id=diagrama_id, **dados))
    db.commit()
    db.refresh(diagrama)
    return diagrama.revisoes


@router.put("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/areas", response_model=list[schemas.SdaiAreaOut])
def substituir_areas(projeto_id: int, diagrama_id: int, payload: schemas.SubstituirListaAreas, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    db.query(SdaiArea).filter(SdaiArea.diagrama_id == diagrama_id).delete()
    for i, item in enumerate(payload.areas):
        dados = item.model_dump()
        dados["ordem"] = i
        db.add(SdaiArea(diagrama_id=diagrama_id, **dados))
    db.commit()
    db.refresh(diagrama)
    return diagrama.areas


@router.put("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/lacos", response_model=list[schemas.SdaiLacoConfigOut])
def substituir_lacos(projeto_id: int, diagrama_id: int, payload: schemas.SubstituirListaLacos, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    db.query(SdaiLacoConfig).filter(SdaiLacoConfig.diagrama_id == diagrama_id).delete()
    for item in payload.lacos:
        db.add(SdaiLacoConfig(diagrama_id=diagrama_id, **item.model_dump()))
    db.commit()
    db.refresh(diagrama)
    return diagrama.lacos


@router.put("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/dispositivos-slc",
            response_model=list[schemas.SdaiSlcDispositivoOut])
def substituir_dispositivos_slc(projeto_id: int, diagrama_id: int, payload: schemas.SubstituirListaDispositivosSlc,
                                 db: Session = Depends(get_db)):
    """Substitui a lista de dispositivos do laço SLC e recalcula endereço e tag de cada um
    (`catalogo.atribuir_enderecos_e_tags` - mesma regra do pacote `sdai_diagrama`, por posição
    dentro de cada laço, respeitando `endereco_fixado`). Não é um delete+recria: cada item com
    `id_interno` reconhecido faz UPDATE na linha existente (preserva a identidade que os
    circuitos NAC de módulo e a causa-efeito referenciam); item sem `id_interno`, ou com um que
    não existe mais neste diagrama, cria uma linha nova com `id_interno` próprio; dispositivo que
    não veio na lista é removido (e qualquer circuito que apontava pra ele perde a referência)."""
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    perfil = _perfil_endereco(diagrama)

    itens = sorted(payload.dispositivos, key=lambda it: (it.laco, it.sequencia))
    entrada = [{"id": it.id_interno or f"(novo, laço {it.laco}, seq. {it.sequencia})", "laco": it.laco,
                "tipo": it.tipo, "endereco_fixado": it.endereco_fixado,
                "numero_endereco": it.numero_endereco if it.endereco_fixado else None} for it in itens]
    atribuidos, erros = sdai_catalogo.atribuir_enderecos_e_tags(perfil, entrada)
    if erros:
        raise HTTPException(422, "; ".join(erros))

    existentes = {d.id_interno: d for d in diagrama.dispositivos_slc}
    mantidos = set()
    salvos = []
    for i, (item, a) in enumerate(zip(itens, atribuidos)):
        obj = existentes.get(item.id_interno) if item.id_interno else None
        if obj is None:
            obj = SdaiSlcDispositivo(diagrama_id=diagrama_id, id_interno=item.id_interno or str(uuid.uuid4()))
            db.add(obj)
        mantidos.add(obj.id_interno)
        obj.laco, obj.sequencia, obj.tipo = item.laco, item.sequencia, item.tipo
        obj.numero_endereco, obj.tag = a["numero_endereco"], a["tag"]
        obj.endereco_fixado = item.endereco_fixado
        obj.area_codigo, obj.modelo = item.area_codigo, item.modelo
        obj.campo_codigo, obj.campo_descricao = item.campo_codigo, item.campo_descricao
        obj.ramal, obj.distancia_anterior_m = item.ramal, item.distancia_anterior_m
        obj.ordem = i
        salvos.append(obj)

    for d in list(diagrama.dispositivos_slc):
        if d.id_interno not in mantidos:
            for c in diagrama.circuitos:
                if c.origem_dispositivo_id == d.id_interno:
                    c.origem_dispositivo_id = None
            db.delete(d)

    # origem dos circuitos de módulo (NAC-R) sempre mostra a tag ATUAL do MC, mesmo que o
    # endereçamento automático tenha acabado de mudar essa tag.
    por_id_interno = {d.id_interno: d for d in salvos}
    for c in diagrama.circuitos:
        if c.origem_dispositivo_id and c.origem_dispositivo_id in por_id_interno:
            c.origem = por_id_interno[c.origem_dispositivo_id].tag

    db.commit()
    db.refresh(diagrama)
    return diagrama.dispositivos_slc


@router.put("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/circuitos",
            response_model=list[schemas.SdaiCircuitoOut])
def substituir_circuitos(projeto_id: int, diagrama_id: int, payload: schemas.SubstituirListaCircuitos,
                          db: Session = Depends(get_db)):
    """Substitui todos os circuitos NAC do diagrama (não os avisadores — ver
    `.../circuitos/{circuito_id}/avisadores`, que tem sua própria substituição
    em lote, igual ao padrão usado em normas/documentos do memorial_sdai)."""
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    por_id_interno = {d.id_interno: d for d in diagrama.dispositivos_slc}
    existentes = {c.nome_circuito: c for c in diagrama.circuitos}
    nomes_mantidos = {item.nome_circuito for item in payload.circuitos}
    for nome, circuito_removido in list(existentes.items()):
        if nome not in nomes_mantidos:
            db.delete(circuito_removido)   # via ORM (não bulk query) para a cascade apagar os avisadores também
            del existentes[nome]
    db.flush()
    for i, item in enumerate(payload.circuitos):
        dados = item.model_dump()
        dados["ordem"] = i
        # origem de NAC de módulo é sempre a tag ATUAL do dispositivo referenciado, nunca o que
        # a tela mandou em "origem" (que pode estar com a tag antiga, de antes de um recálculo).
        if dados.get("origem_dispositivo_id"):
            mod = por_id_interno.get(dados["origem_dispositivo_id"])
            if not mod:
                raise HTTPException(422, f"Circuito {item.nome_circuito}: dispositivo de origem não existe mais "
                                          f"neste diagrama.")
            dados["origem"] = mod.tag
        existente = existentes.get(item.nome_circuito)
        if existente:
            for campo, valor in dados.items():
                setattr(existente, campo, valor)
        else:
            db.add(SdaiCircuito(diagrama_id=diagrama_id, **dados))
    db.commit()
    db.refresh(diagrama)
    return diagrama.circuitos


@router.put("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/circuitos/{circuito_id}/avisadores",
            response_model=list[schemas.SdaiAvisadorOut])
def substituir_avisadores(projeto_id: int, diagrama_id: int, circuito_id: int,
                           payload: schemas.SubstituirListaAvisadores, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    circuito = next((c for c in diagrama.circuitos if c.id == circuito_id), None)
    if not circuito:
        raise HTTPException(404, "Circuito NAC não encontrado neste diagrama.")
    itens = sorted(payload.avisadores, key=lambda it: it.sequencia)
    # tag automática (igual ao pacote sdai_diagrama): {circuito}AVnn, reiniciando a cada circuito -
    # aqui todos os itens são do MESMO circuito (a lista inteira é substituída de uma vez).
    atribuidos = sdai_catalogo.atribuir_tags_avisadores([{"circuito": circuito.nome_circuito} for _ in itens])
    db.query(SdaiAvisador).filter(SdaiAvisador.circuito_id == circuito_id).delete()
    for i, (item, a) in enumerate(zip(itens, atribuidos)):
        dados = item.model_dump()
        dados["sequencia"] = dados.get("sequencia") or i
        dados["tag"] = a["tag"]
        db.add(SdaiAvisador(circuito_id=circuito_id, **dados))
    db.commit()
    db.refresh(circuito)
    return circuito.avisadores


@router.get("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/causa-efeito", response_model=schemas.CausaEfeitoDados)
def obter_causa_efeito(projeto_id: int, diagrama_id: int, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    return _causa_efeito_obj(diagrama)


@router.put("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/causa-efeito", response_model=schemas.CausaEfeitoDados)
def salvar_causa_efeito(projeto_id: int, diagrama_id: int, payload: schemas.CausaEfeitoDados, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    conteudo = payload.model_dump_json()
    if diagrama.causa_efeito:
        diagrama.causa_efeito.dados = conteudo
    else:
        db.add(SdaiCausaEfeito(diagrama_id=diagrama_id, dados=conteudo))
    db.commit()
    return payload


# ---------------------------------------------------------------------------
# Cálculos elétricos (core.sdai_eletrica)
# ---------------------------------------------------------------------------

@router.post("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/calcular-slc",
             response_model=list[schemas.CalculoSlcLacoOut])
def calcular_slc(projeto_id: int, diagrama_id: int, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    tab = _tab_resistividade_dict(db)
    resultados = []
    for laco_cfg in diagrama.lacos:
        dispositivos_orm = sorted(
            (d for d in diagrama.dispositivos_slc if d.laco == laco_cfg.laco),
            key=lambda d: (d.ramal, d.sequencia),
        )
        if not dispositivos_orm:
            continue
        dispositivos = [sdai_eletrica.DispositivoSlc(tag=d.tag, distancia_anterior_m=d.distancia_anterior_m,
                                                       ramal=d.ramal) for d in dispositivos_orm]
        try:
            resultado, mem = sdai_eletrica.calcular_slc(
                dispositivos, classe=laco_cfg.classe, secao_mm2=laco_cfg.secao_mm2, tab_resistividade=tab,
                distancia_retorno_m=laco_cfg.distancia_retorno_m,
                resistencia_max_ohm=laco_cfg.resistencia_max_ohm, comprimento_max_m=laco_cfg.comprimento_max_m,
                capacitancia_pf_m=laco_cfg.capacitancia_pf_m, capacitancia_max_uf=laco_cfg.capacitancia_max_uf,
            )
        except ValueError as e:
            raise HTTPException(422, str(e))
        resultados.append(schemas.CalculoSlcLacoOut(laco=laco_cfg.laco, resultado=resultado, memoria=_mem_passos_out(mem)))
    return resultados


@router.post("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/calcular-nac",
             response_model=list[schemas.CalculoNacCircuitoOut])
def calcular_nac(projeto_id: int, diagrama_id: int, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    tab = _tab_resistividade_dict(db)
    resultados = []
    for circuito in diagrama.circuitos:
        avisadores_orm = sorted(circuito.avisadores, key=lambda a: a.sequencia)
        if not avisadores_orm:
            continue
        avisadores = [sdai_eletrica.AvisadorNac(tag=a.tag, distancia_anterior_m=a.distancia_anterior_m,
                                                  corrente_alarme_a=a.corrente_alarme_a,
                                                  tensao_minima_dispositivo_v=a.tensao_minima_dispositivo_v)
                      for a in avisadores_orm]
        try:
            resultado, mem = sdai_eletrica.calcular_nac(
                avisadores, secao_mm2=circuito.secao_mm2, tab_resistividade=tab,
                tensao_nominal_v=circuito.tensao_nominal_v, queda_admissivel_pct=circuito.queda_admissivel_pct,
                corrente_max_central_a=circuito.corrente_max_central_a,
                resistencia_max_central_ohm=circuito.resistencia_max_central_ohm,
            )
        except ValueError as e:
            raise HTTPException(422, str(e))
        resultados.append(schemas.CalculoNacCircuitoOut(circuito_id=circuito.id, nome_circuito=circuito.nome_circuito,
                                                          resultado=resultado, memoria=_mem_passos_out(mem)))
    return resultados


# ---------------------------------------------------------------------------
# Planilha (.xlsx): construção em memória, exportação e importação
# ---------------------------------------------------------------------------

_CAMPOS_PROJETO_ROTULO = {
    "tecnologia": "Tecnologia / central", "tag_painel": "Tag do painel / central", "cliente": "Cliente",
    "obra_1": "Obra - linha 1", "obra_2": "Obra - linha 2 (endereço)", "obra_3": "Obra - linha 3 (cidade / estado)",
    "titulo1": "Título 1", "titulo2": "Título 2", "documento": "Número do documento",
    "num_tipo": "Nº PREVENT - tipo", "num_discip": "Nº PREVENT - disciplina", "num_projeto": "Nº PREVENT - projeto",
    "num_seq": "Nº PREVENT - sequencial", "rev": "Revisão", "projetista": "Projetista", "escala": "Escala",
}


def _construir_planilha(diagrama: SdaiDiagrama) -> openpyxl.Workbook:
    """Monta, em memória, a MESMA estrutura de abas/colunas que
    `app.sdai_diagrama.dados.ler_planilha()` espera — reaproveitada tanto por
    `/exportar-planilha.xlsx` quanto por `/gerar-diagrama.dxf|.pdf` (helper
    único, usado pelos dois)."""
    wb = openpyxl.Workbook()

    ws = wb.active
    ws.title = "Projeto"
    ws.append(["Chave", "Campo", "Valor"])
    for chave, rotulo in _CAMPOS_PROJETO_ROTULO.items():
        ws.append([chave, rotulo, getattr(diagrama, chave)])

    ws = wb.create_sheet("Revisoes")
    ws.append(["Rev", "T.E.", "Descrição", "Des.", "Proj.", "Ver.", "Apr.", "Data"])
    for r in sorted(diagrama.revisoes, key=lambda r: r.ordem):
        ws.append([r.rev, r.te, r.descricao, r.des, r.proj, r.ver, r.apr, r.data])

    ws = wb.create_sheet("Areas")
    ws.append(["Código", "Linha 1", "Linha 2"])
    for a in sorted(diagrama.areas, key=lambda a: a.ordem):
        ws.append([a.codigo, a.linha1, a.linha2])

    ws = wb.create_sheet("SLC")
    ws.append(["Laço", "Sequência no cabo", "Tipo", "Endereço (nº)", "Tag", "Área", "Modelo",
               "Equip. campo código", "Equip. campo descrição", "Endereço fixado?"])
    for d in sorted(diagrama.dispositivos_slc, key=lambda d: d.ordem):
        ws.append([d.laco, d.sequencia, d.tipo, d.numero_endereco, d.tag, d.area_codigo, d.modelo,
                   d.campo_codigo, d.campo_descricao, "SIM" if d.endereco_fixado else ""])

    por_id_interno = {d.id_interno: d for d in diagrama.dispositivos_slc}
    ws = wb.create_sheet("Circuitos")
    ws.append(["Circuito", "Origem", "Área", "ELR"])
    for c in sorted(diagrama.circuitos, key=lambda c: c.ordem):
        mod = por_id_interno.get(c.origem_dispositivo_id) if c.origem_dispositivo_id else None
        ws.append([c.nome_circuito, mod.tag if mod else c.origem, c.area_codigo, c.elr])

    ws = wb.create_sheet("Avisadores")
    ws.append(["Circuito", "Sequência", "Tag", "Área", "Modelo"])
    for c in sorted(diagrama.circuitos, key=lambda c: c.ordem):
        for av in sorted(c.avisadores, key=lambda a: a.sequencia):
            ws.append([c.nome_circuito, av.sequencia, av.tag, av.area_codigo, av.modelo])

    ce = _causa_efeito_obj(diagrama)
    ws = wb.create_sheet("CausaEfeito")
    ws.append([""] + ce.saidas)
    for i, entrada in enumerate(ce.entradas):
        linha = [_texto_entrada_ce(entrada, por_id_interno)]
        for j in range(len(ce.saidas)):
            linha.append("X" if ce.marcas.get(f"{i},{j}") else "")
        ws.append(linha)

    return wb


def _salvar_planilha_temporaria(diagrama: SdaiDiagrama, pasta: Path) -> Path:
    wb = _construir_planilha(diagrama)
    caminho = pasta / "entrada.xlsx"
    wb.save(str(caminho))
    return caminho


@router.get("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/exportar-planilha.xlsx")
def exportar_planilha(projeto_id: int, diagrama_id: int, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    wb = _construir_planilha(diagrama)
    import io
    buf = io.BytesIO()
    wb.save(buf)
    nome = f"{_nome_diagrama(diagrama)}.xlsx"
    return Response(content=buf.getvalue(), media_type=XLSX_MEDIA,
                     headers={"Content-Disposition": f'attachment; filename="{nome}"'})


@router.post("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/importar-planilha",
             response_model=schemas.ImportarPlanilhaOut)
def importar_planilha(projeto_id: int, diagrama_id: int, arquivo: UploadFile = File(...), db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    with tempfile.TemporaryDirectory(prefix="sdai_import_") as tmp:
        caminho = Path(tmp) / "entrada.xlsx"
        caminho.write_bytes(arquivo.file.read())
        try:
            d = sdai_dados.ler_planilha(str(caminho))
        except sdai_dados.ErroEntrada as e:
            return schemas.ImportarPlanilhaOut(erros=[str(e)])
        erros, avisos = sdai_dados.validar(d)
        if erros:
            return schemas.ImportarPlanilhaOut(erros=erros, avisos=avisos)

        proj = d["projeto"]
        diagrama.tecnologia = proj["tecnologia"]
        diagrama.tag_painel = proj.get("tag_painel") or diagrama.tag_painel
        diagrama.cliente = proj["cliente"]
        diagrama.obra_1, diagrama.obra_2, diagrama.obra_3 = (proj["obra"] + ["", "", ""])[:3]
        diagrama.titulo1, diagrama.titulo2 = proj["titulo1"], proj["titulo2"]
        diagrama.documento = proj["documento"]
        diagrama.num_tipo, diagrama.num_discip = proj["num_tipo"], proj["num_discip"]
        diagrama.num_projeto, diagrama.num_seq = proj["num_projeto"], proj["num_seq"]
        diagrama.rev, diagrama.projetista, diagrama.escala = proj["rev"], proj["projetista"], proj["escala"]

        db.query(SdaiRevisao).filter(SdaiRevisao.diagrama_id == diagrama_id).delete()
        for i, rv in enumerate(proj["revisoes"]):
            rev, te, descricao, des, pj, ver, apr, data = (list(rv) + [""] * 8)[:8]
            db.add(SdaiRevisao(diagrama_id=diagrama_id, rev=rev, te=te, descricao=descricao, des=des,
                                proj=pj, ver=ver, apr=apr, data=data, ordem=i))

        db.query(SdaiArea).filter(SdaiArea.diagrama_id == diagrama_id).delete()
        for i, (codigo, (linha1, linha2)) in enumerate(d["areas"].items()):
            db.add(SdaiArea(diagrama_id=diagrama_id, codigo=codigo, linha1=linha1, linha2=linha2, ordem=i))

        lacos_existentes = {lc.laco for lc in diagrama.lacos}
        for laco_num in sorted({x["laco"] for x in d["slc"]}):
            if laco_num not in lacos_existentes:
                db.add(SdaiLacoConfig(diagrama_id=diagrama_id, laco=laco_num))

        # os endereços/tags já vêm calculados pelo `validar()` (ver app/sdai_diagrama/dados.py) -
        # a planilha é só informativa; o `id_interno` é novo pra cada dispositivo importado.
        db.query(SdaiSlcDispositivo).filter(SdaiSlcDispositivo.diagrama_id == diagrama_id).delete()
        db.flush()
        dispositivos_criados = []
        for i, x in enumerate(d["slc"]):
            obj = SdaiSlcDispositivo(
                diagrama_id=diagrama_id, id_interno=str(uuid.uuid4()), laco=x["laco"], sequencia=x["seq"],
                tipo=x["tipo"], numero_endereco=x.get("numero_endereco"),
                endereco_fixado=bool(x.get("endereco_fixado")),
                tag=x["tag"], area_codigo=x["area"], modelo=x["modelo"],
                campo_codigo=x["campo_cod"], campo_descricao=x["campo_desc"],
                ramal="principal", distancia_anterior_m=0.0, ordem=i,
            )
            db.add(obj)
            dispositivos_criados.append(obj)
        por_tag = {obj.tag: obj for obj in dispositivos_criados}

        circuitos_antigos_ids = [c.id for c in diagrama.circuitos]
        if circuitos_antigos_ids:
            db.query(SdaiAvisador).filter(SdaiAvisador.circuito_id.in_(circuitos_antigos_ids)).delete(synchronize_session=False)
        db.query(SdaiCircuito).filter(SdaiCircuito.diagrama_id == diagrama_id).delete()
        for i, c in enumerate(d["circuitos"]):
            mod = por_tag.get(c.get("origem_tag")) if c["origem_tipo"] == "MODULO" else None
            circuito_orm = SdaiCircuito(diagrama_id=diagrama_id, nome_circuito=c["circuito"],
                                         origem=mod.tag if mod else c["origem"],
                                         origem_dispositivo_id=mod.id_interno if mod else None,
                                         area_codigo=c["area"], elr=c["elr"], ordem=i)
            db.add(circuito_orm)
            db.flush()
            for av in [a for a in d["avisadores"] if a["circuito"] == c["circuito"]]:
                db.add(SdaiAvisador(circuito_id=circuito_orm.id, sequencia=av["seq"], tag=av["tag"],
                                     area_codigo=av["area"], modelo=av["modelo"],
                                     distancia_anterior_m=0.0, corrente_alarme_a=0.0))

        # a planilha standalone não tem id_interno - entradas de causa-efeito importadas de Excel
        # viram texto livre (sem dispositivo_id); a tela pode depois ligá-las a um dispositivo.
        ce = d["ce"]
        conteudo_ce = json.dumps({
            "entradas": [{"dispositivo_id": None, "rotulo_livre": e} for e in ce["entradas"]],
            "saidas": ce["saidas"],
            "marcas": {f"{i},{j}": True for (i, j) in ce["marcas"]},
        }, ensure_ascii=False)
        if diagrama.causa_efeito:
            diagrama.causa_efeito.dados = conteudo_ce
        else:
            db.add(SdaiCausaEfeito(diagrama_id=diagrama_id, dados=conteudo_ce))

        db.commit()
        return schemas.ImportarPlanilhaOut(
            erros=[], avisos=avisos, importado=True, num_areas=len(d["areas"]),
            num_dispositivos_slc=len(d["slc"]), num_circuitos=len(d["circuitos"]),
            num_avisadores=len(d["avisadores"]),
        )


# ---------------------------------------------------------------------------
# Geração do diagrama trifilar (.dxf / .pdf)
# ---------------------------------------------------------------------------

def _gerar_arquivo_diagrama(diagrama: SdaiDiagrama, com_pdf: bool) -> dict:
    with tempfile.TemporaryDirectory(prefix="sdai_diagrama_") as tmp:
        tmp_path = Path(tmp)
        caminho_xlsx = _salvar_planilha_temporaria(diagrama, tmp_path)
        resultado = gerar_projeto(str(caminho_xlsx), str(tmp_path), nome=_nome_diagrama(diagrama),
                                   pdf=com_pdf, log=lambda *_a, **_k: None)
        if resultado["erros"]:
            return resultado
        caminho_saida = resultado["pdf"] if com_pdf else resultado["dxf"]
        resultado["_conteudo"] = Path(caminho_saida).read_bytes()
        return resultado


@router.post("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/gerar-diagrama.dxf")
def gerar_diagrama_dxf(projeto_id: int, diagrama_id: int, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    resultado = _gerar_arquivo_diagrama(diagrama, com_pdf=False)
    if resultado["erros"]:
        raise HTTPException(422, "; ".join(resultado["erros"]))
    headers = {"Content-Disposition": f'attachment; filename="{_nome_diagrama(diagrama)}.dxf"'}
    if resultado["avisos"]:
        headers["X-Avisos"] = str(len(resultado["avisos"]))
    if resultado["problemas"]:
        headers["X-Problemas-Desenho"] = str(len(resultado["problemas"]))
    return Response(content=resultado["_conteudo"], media_type=DXF_MEDIA, headers=headers)


@router.post("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/gerar-diagrama.pdf")
def gerar_diagrama_pdf(projeto_id: int, diagrama_id: int, db: Session = Depends(get_db)):
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    resultado = _gerar_arquivo_diagrama(diagrama, com_pdf=True)
    if resultado["erros"]:
        raise HTTPException(422, "; ".join(resultado["erros"]))
    headers = {"Content-Disposition": f'attachment; filename="{_nome_diagrama(diagrama)}.pdf"'}
    if resultado["avisos"]:
        headers["X-Avisos"] = str(len(resultado["avisos"]))
    if resultado["problemas"]:
        headers["X-Problemas-Desenho"] = str(len(resultado["problemas"]))
    return Response(content=resultado["_conteudo"], media_type=PDF_MEDIA, headers=headers)


@router.post("/api/projetos/{projeto_id}/sdai-circuitos/{diagrama_id}/previa-diagrama")
def previa_diagrama(projeto_id: int, diagrama_id: int, db: Session = Depends(get_db)):
    """Roda o mesmo `ler_planilha`+`validar` que a geração usaria, SEM gerar
    nenhum arquivo — para a tela mostrar erros/avisos antes do usuário clicar
    em gerar."""
    diagrama = _get_diagrama(db, projeto_id, diagrama_id)
    with tempfile.TemporaryDirectory(prefix="sdai_previa_") as tmp:
        caminho = _salvar_planilha_temporaria(diagrama, Path(tmp))
        d = sdai_dados.ler_planilha(str(caminho))
        erros, avisos = sdai_dados.validar(d)
    return {"erros": erros, "avisos": avisos}
