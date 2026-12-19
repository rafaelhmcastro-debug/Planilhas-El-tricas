"""
Router do módulo "Memorial Descritivo SDAI": CRUD do memorial (dados do
projeto, normas, documentos, soluções, revisões) por projeto, prévia (Etapa
5), geração do .docx/.pdf e duplicação entre projetos — mais um CRUD global
separado para a biblioteca de normas (`/api/normas-biblioteca`), reutilizável
entre memoriais e projetos (Etapa 2 do prompt do módulo).

Decisão de projeto (não há conceito de "pasta do projeto" em lugar algum
deste código — `Projeto` não guarda nenhum caminho de sistema de arquivos):
a geração devolve o .docx como download do navegador (`Content-Disposition:
attachment`), igual ao padrão já usado em `risco5419/exportacao_docx.py` via
`routers/risco5419.py`, em vez do "salvo na pasta do projeto" do prompt
original, que não tem onde se encaixar no app atual.
"""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from .. import models
from ..database import get_db
from ..memorial_sdai import gerador, schemas, validacoes
from ..memorial_sdai.modelos import (
    MemorialSdai, MemorialSdaiDocumento, MemorialSdaiNorma, MemorialSdaiRevisao,
    MemorialSdaiSolucao, NormaBiblioteca,
)

DOCX_MEDIA = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PDF_MEDIA = "application/pdf"

router = APIRouter(tags=["memorial_sdai"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_projeto(db, projeto_id):
    projeto = db.get(models.Projeto, projeto_id)
    if not projeto:
        raise HTTPException(404, "Projeto não encontrado.")
    return projeto


def _get_memorial(db, projeto_id, memorial_id) -> MemorialSdai:
    memorial = (
        db.query(MemorialSdai)
        .options(
            joinedload(MemorialSdai.normas), joinedload(MemorialSdai.documentos),
            joinedload(MemorialSdai.solucoes), joinedload(MemorialSdai.revisoes),
        )
        .filter(MemorialSdai.id == memorial_id)
        .first()
    )
    if not memorial or memorial.projeto_id != projeto_id:
        raise HTTPException(404, "Memorial SDAI não encontrado.")
    return memorial


def _nome_arquivo_sanitizado(texto: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "_", (texto or "").strip()) or "sem_numero"


def _nome_memorial(memorial) -> str:
    numero = _nome_arquivo_sanitizado(memorial.numero_documento)
    # "Rev. 0"/"Rev.0"/"0" -> "0" (o "R" do nome de arquivo é literal, vem
    # só daqui — não duplicar com o que já estiver em `memorial.revisao`).
    revisao = re.sub(r"(?i)^rev\.?\s*", "", (memorial.revisao or "").strip())
    revisao = _nome_arquivo_sanitizado(revisao)
    return f"{numero}_R{revisao or '0'}_Memorial_Descritivo_SDAI"


def _normas_como_dict(memorial) -> list[dict]:
    return [
        {"orgao": n.orgao, "codigo": n.codigo, "ano": n.ano, "titulo": n.titulo}
        for n in sorted(memorial.normas, key=lambda n: n.ordem)
    ]


def _documentos_selecionados(memorial) -> tuple[set, list[dict]]:
    """Separa os documentos do checklist (`chave` fixa, Seção 3) dos extras
    (`chave` nula, título/descrição livres) — os dois só contam se
    `selecionado`."""
    chaves = {d.chave for d in memorial.documentos if d.selecionado and d.chave}
    extras = [
        {"titulo": d.titulo, "descricao": d.descricao}
        for d in sorted(memorial.documentos, key=lambda d: d.ordem)
        if d.selecionado and not d.chave
    ]
    return chaves, extras


def _solucoes_selecionadas(memorial) -> set:
    return {s.chave for s in memorial.solucoes}


def _infra_selecionada(mapa, solucoes_efetivas: set) -> set:
    chaves_infra = {r["solucao"] for r in mapa.get("regras_titulo", []) if r["solucao"].startswith("infra_")}
    return solucoes_efetivas & chaves_infra


def _gerar_documento(memorial) -> tuple:
    """Monta o .docx completo (remoção + campos + referência + extras) e
    devolve `(doc, relatorio_remocao, mapa, solucoes_efetivas)`."""
    mapa = gerador.carregar_mapa()
    doc = gerador.abrir_modelo()
    solucoes = _solucoes_selecionadas(memorial)
    documentos_chaves, extras = _documentos_selecionados(memorial)
    solucoes_efetivas = gerador.resolver_derivadas(mapa, solucoes)

    relatorio = gerador.gerar_a_partir_da_selecao(doc, mapa, solucoes, documentos_chaves)
    gerador.inserir_documentos_extras(doc, extras)
    normas = _normas_como_dict(memorial)
    if normas:
        gerador.substituir_documentos_referencia(doc, normas)
    campos = gerador.campos_do_memorial(memorial)
    gerador.substituir_campos(doc, campos)
    return doc, relatorio, mapa, solucoes_efetivas


# ---------------------------------------------------------------------------
# CRUD do memorial
# ---------------------------------------------------------------------------

@router.get("/api/projetos/{projeto_id}/memorial-sdai", response_model=list[schemas.MemorialSdaiOut])
def listar_memoriais(projeto_id: int, db: Session = Depends(get_db)):
    _get_projeto(db, projeto_id)
    return db.query(MemorialSdai).filter(MemorialSdai.projeto_id == projeto_id).order_by(MemorialSdai.id.desc()).all()


@router.post("/api/projetos/{projeto_id}/memorial-sdai", response_model=schemas.MemorialSdaiOut)
def criar_memorial(projeto_id: int, payload: schemas.MemorialSdaiIn, db: Session = Depends(get_db)):
    _get_projeto(db, projeto_id)
    memorial = MemorialSdai(projeto_id=projeto_id, **payload.model_dump())
    db.add(memorial)
    db.commit()
    db.refresh(memorial)
    return memorial


@router.get("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}", response_model=schemas.MemorialSdaiOut)
def obter_memorial(projeto_id: int, memorial_id: int, db: Session = Depends(get_db)):
    return _get_memorial(db, projeto_id, memorial_id)


@router.put("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}", response_model=schemas.MemorialSdaiOut)
def atualizar_memorial(projeto_id: int, memorial_id: int, payload: schemas.MemorialSdaiIn, db: Session = Depends(get_db)):
    memorial = _get_memorial(db, projeto_id, memorial_id)
    for campo, valor in payload.model_dump().items():
        setattr(memorial, campo, valor)
    db.commit()
    db.refresh(memorial)
    return memorial


@router.delete("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}")
def remover_memorial(projeto_id: int, memorial_id: int, db: Session = Depends(get_db)):
    memorial = _get_memorial(db, projeto_id, memorial_id)
    db.delete(memorial)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Normas / documentos / soluções (substituição em lote, na ordem do usuário)
# ---------------------------------------------------------------------------

@router.put("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}/normas", response_model=list[schemas.MemorialSdaiNormaOut])
def substituir_normas(projeto_id: int, memorial_id: int, payload: schemas.SubstituirListaNormas, db: Session = Depends(get_db)):
    memorial = _get_memorial(db, projeto_id, memorial_id)
    db.query(MemorialSdaiNorma).filter(MemorialSdaiNorma.memorial_id == memorial_id).delete()
    for i, item in enumerate(payload.normas):
        dados = item.model_dump()
        dados.setdefault("ordem", i)
        dados["ordem"] = i
        db.add(MemorialSdaiNorma(memorial_id=memorial_id, **dados))
    db.commit()
    db.refresh(memorial)
    return memorial.normas


@router.put("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}/documentos", response_model=list[schemas.MemorialSdaiDocumentoOut])
def substituir_documentos(projeto_id: int, memorial_id: int, payload: schemas.SubstituirListaDocumentos, db: Session = Depends(get_db)):
    memorial = _get_memorial(db, projeto_id, memorial_id)
    db.query(MemorialSdaiDocumento).filter(MemorialSdaiDocumento.memorial_id == memorial_id).delete()
    for i, item in enumerate(payload.documentos):
        dados = item.model_dump()
        dados["ordem"] = i
        db.add(MemorialSdaiDocumento(memorial_id=memorial_id, **dados))
    db.commit()
    db.refresh(memorial)
    return memorial.documentos


@router.put("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}/solucoes", response_model=list[schemas.MemorialSdaiSolucaoOut])
def substituir_solucoes(projeto_id: int, memorial_id: int, payload: schemas.SubstituirListaSolucoes, db: Session = Depends(get_db)):
    memorial = _get_memorial(db, projeto_id, memorial_id)
    db.query(MemorialSdaiSolucao).filter(MemorialSdaiSolucao.memorial_id == memorial_id).delete()
    for chave in payload.solucoes:
        db.add(MemorialSdaiSolucao(memorial_id=memorial_id, chave=chave))
    db.commit()
    db.refresh(memorial)
    return memorial.solucoes


@router.post("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}/revisoes", response_model=schemas.MemorialSdaiRevisaoOut)
def criar_revisao(projeto_id: int, memorial_id: int, payload: schemas.MemorialSdaiRevisaoIn, db: Session = Depends(get_db)):
    _get_memorial(db, projeto_id, memorial_id)
    revisao = MemorialSdaiRevisao(memorial_id=memorial_id, **payload.model_dump())
    db.add(revisao)
    db.commit()
    db.refresh(revisao)
    return revisao


@router.get("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}/revisoes", response_model=list[schemas.MemorialSdaiRevisaoOut])
def listar_revisoes(projeto_id: int, memorial_id: int, db: Session = Depends(get_db)):
    memorial = _get_memorial(db, projeto_id, memorial_id)
    return memorial.revisoes


# ---------------------------------------------------------------------------
# Prévia (Etapa 5): bloqueantes/avisos + sumário resultante, sem gerar nada
# ---------------------------------------------------------------------------

@router.post("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}/previa", response_model=schemas.PreviaOut)
def previa(projeto_id: int, memorial_id: int, db: Session = Depends(get_db)):
    memorial = _get_memorial(db, projeto_id, memorial_id)
    mapa = gerador.carregar_mapa()
    solucoes = _solucoes_selecionadas(memorial)
    documentos_chaves, _extras = _documentos_selecionados(memorial)
    normas = _normas_como_dict(memorial)
    solucoes_efetivas = gerador.resolver_derivadas(mapa, solucoes)
    infra = _infra_selecionada(mapa, solucoes_efetivas)

    validacao = validacoes.validar(memorial, solucoes_efetivas, documentos_chaves, normas, infra)

    doc = gerador.abrir_modelo()
    relatorio = gerador.gerar_a_partir_da_selecao(doc, mapa, solucoes, documentos_chaves)

    return schemas.PreviaOut(
        bloqueantes=validacao["bloqueantes"],
        avisos=validacao["avisos"],
        removidos=relatorio.get("removidos", []),
        mantidos=relatorio.get("mantidos", []),
        titulos_nao_encontrados=relatorio.get("titulos_nao_encontrados", []),
    )


# ---------------------------------------------------------------------------
# Geração (.docx / .pdf) e duplicação
# ---------------------------------------------------------------------------

@router.post("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}/memorial.docx")
def gerar_docx(projeto_id: int, memorial_id: int, db: Session = Depends(get_db)):
    memorial = _get_memorial(db, projeto_id, memorial_id)
    mapa = gerador.carregar_mapa()
    solucoes_efetivas = gerador.resolver_derivadas(mapa, _solucoes_selecionadas(memorial))
    documentos_chaves, _extras = _documentos_selecionados(memorial)
    normas = _normas_como_dict(memorial)
    infra = _infra_selecionada(mapa, solucoes_efetivas)

    validacao = validacoes.validar(memorial, solucoes_efetivas, documentos_chaves, normas, infra)
    if validacao["bloqueantes"]:
        raise HTTPException(422, "; ".join(validacao["bloqueantes"]))

    doc, _relatorio, mapa, solucoes_efetivas = _gerar_documento(memorial)

    todas_chaves_solucao = {r["solucao"] for r in mapa.get("regras_titulo", [])} | set(mapa.get("derivadas", {}))
    solucoes_excluidas = todas_chaves_solucao - solucoes_efetivas
    ocorrencias = validacoes.escanear_ocorrencias_suspeitas(doc, solucoes_excluidas, mapa)

    import io
    buf = io.BytesIO()
    doc.save(buf)
    conteudo = buf.getvalue()

    headers = {"Content-Disposition": f'attachment; filename="{_nome_memorial(memorial)}.docx"'}
    if ocorrencias:
        headers["X-Ocorrencias-Suspeitas"] = str(len(ocorrencias))
    return Response(content=conteudo, media_type=DOCX_MEDIA, headers=headers)


@router.post("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}/memorial-ocorrencias-suspeitas")
def listar_ocorrencias_suspeitas(projeto_id: int, memorial_id: int, db: Session = Depends(get_db)):
    """Mesma geração do `.docx`, mas devolve só a lista de ocorrências
    suspeitas (Seção 6: trechos de uma solução excluída que sobraram no
    texto) — companheiro de `/memorial.docx` para a tela de revisão final,
    sem repetir o download do arquivo."""
    memorial = _get_memorial(db, projeto_id, memorial_id)
    doc, _relatorio, mapa, solucoes_efetivas = _gerar_documento(memorial)
    todas_chaves_solucao = {r["solucao"] for r in mapa.get("regras_titulo", [])} | set(mapa.get("derivadas", {}))
    solucoes_excluidas = todas_chaves_solucao - solucoes_efetivas
    return validacoes.escanear_ocorrencias_suspeitas(doc, solucoes_excluidas, mapa)


@router.post("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}/memorial.pdf")
def gerar_pdf(projeto_id: int, memorial_id: int, db: Session = Depends(get_db)):
    """Converte o .docx gerado para PDF via LibreOffice headless, quando
    disponível. A conversão headless simples NÃO recalcula o sumário/TOC
    (só o Word, ao abrir com `w:updateFields`, faz isso) — o PDF pode sair
    com o índice desatualizado; preferimos documentar essa limitação a
    implementar aqui o fluxo UNO de atualização de campos (usado só como
    verificação manual de desenvolvimento nesta sessão), que exigiria subir
    um listener `soffice` de longa duração dentro do app empacotado."""
    soffice = shutil.which("soffice")
    if not soffice:
        raise HTTPException(
            501,
            "LibreOffice (soffice) não foi encontrado neste computador — instale o LibreOffice "
            "para habilitar a exportação em PDF, ou gere o .docx e exporte para PDF a partir do Word.",
        )
    memorial = _get_memorial(db, projeto_id, memorial_id)
    mapa = gerador.carregar_mapa()
    solucoes_efetivas = gerador.resolver_derivadas(mapa, _solucoes_selecionadas(memorial))
    documentos_chaves, _extras = _documentos_selecionados(memorial)
    normas = _normas_como_dict(memorial)
    infra = _infra_selecionada(mapa, solucoes_efetivas)
    validacao = validacoes.validar(memorial, solucoes_efetivas, documentos_chaves, normas, infra)
    if validacao["bloqueantes"]:
        raise HTTPException(422, "; ".join(validacao["bloqueantes"]))

    doc, _relatorio, _mapa, _efetivas = _gerar_documento(memorial)

    with tempfile.TemporaryDirectory(prefix="memorial_sdai_pdf_") as tmp:
        tmp_path = Path(tmp)
        docx_path = tmp_path / "memorial.docx"
        doc.save(str(docx_path))
        resultado = subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(tmp_path), str(docx_path)],
            capture_output=True, timeout=120,
        )
        pdf_path = tmp_path / "memorial.pdf"
        if resultado.returncode != 0 or not pdf_path.exists():
            raise HTTPException(500, "Falha ao converter o memorial para PDF via LibreOffice.")
        conteudo = pdf_path.read_bytes()

    return Response(
        content=conteudo, media_type=PDF_MEDIA,
        headers={"Content-Disposition": f'attachment; filename="{_nome_memorial(memorial)}.pdf"'},
    )


@router.post("/api/projetos/{projeto_id}/memorial-sdai/{memorial_id}/duplicar", response_model=schemas.MemorialSdaiOut)
def duplicar_memorial(projeto_id: int, memorial_id: int, payload: schemas.DuplicarMemorialIn, db: Session = Depends(get_db)):
    memorial = _get_memorial(db, projeto_id, memorial_id)
    _get_projeto(db, payload.projeto_id_destino)

    novo = MemorialSdai(
        projeto_id=payload.projeto_id_destino,
        cliente=memorial.cliente, municipio=memorial.municipio, uf=memorial.uf,
        empreendimento=memorial.empreendimento, numero_documento=memorial.numero_documento,
        revisao=memorial.revisao, data=memorial.data,
        elaborado_por=memorial.elaborado_por, verificado_por=memorial.verificado_por,
        aprovado_por=memorial.aprovado_por, responsavel_tecnico=memorial.responsavel_tecnico,
        crea=memorial.crea, situacao="rascunho",
    )
    db.add(novo)
    db.flush()
    for n in memorial.normas:
        db.add(MemorialSdaiNorma(memorial_id=novo.id, norma_biblioteca_id=n.norma_biblioteca_id,
                                  orgao=n.orgao, codigo=n.codigo, ano=n.ano, titulo=n.titulo, ordem=n.ordem))
    for d in memorial.documentos:
        db.add(MemorialSdaiDocumento(memorial_id=novo.id, chave=d.chave, titulo=d.titulo,
                                      descricao=d.descricao, ordem=d.ordem, selecionado=d.selecionado))
    for s in memorial.solucoes:
        db.add(MemorialSdaiSolucao(memorial_id=novo.id, chave=s.chave))
    db.commit()
    db.refresh(novo)
    return novo


# ---------------------------------------------------------------------------
# Biblioteca global de normas (CRUD independente de projeto/memorial)
# ---------------------------------------------------------------------------

@router.get("/api/normas-biblioteca", response_model=list[schemas.NormaBibliotecaOut])
def listar_normas_biblioteca(db: Session = Depends(get_db)):
    return db.query(NormaBiblioteca).order_by(NormaBiblioteca.ordem, NormaBiblioteca.id).all()


@router.post("/api/normas-biblioteca", response_model=schemas.NormaBibliotecaOut)
def criar_norma_biblioteca(payload: schemas.NormaBibliotecaIn, db: Session = Depends(get_db)):
    norma = NormaBiblioteca(**payload.model_dump())
    db.add(norma)
    db.commit()
    db.refresh(norma)
    return norma


@router.put("/api/normas-biblioteca/{norma_id}", response_model=schemas.NormaBibliotecaOut)
def atualizar_norma_biblioteca(norma_id: int, payload: schemas.NormaBibliotecaIn, db: Session = Depends(get_db)):
    norma = db.get(NormaBiblioteca, norma_id)
    if not norma:
        raise HTTPException(404, "Norma não encontrada na biblioteca.")
    for campo, valor in payload.model_dump().items():
        setattr(norma, campo, valor)
    db.commit()
    db.refresh(norma)
    return norma


@router.delete("/api/normas-biblioteca/{norma_id}")
def remover_norma_biblioteca(norma_id: int, db: Session = Depends(get_db)):
    norma = db.get(NormaBiblioteca, norma_id)
    if not norma:
        raise HTTPException(404, "Norma não encontrada na biblioteca.")
    db.delete(norma)
    db.commit()
    return {"ok": True}
