from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

UFS_VALIDAS = {
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG",
    "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
}


class MemorialSdaiIn(BaseModel):
    cliente: str = ""
    municipio: str = ""
    uf: str = ""
    empreendimento: str = ""
    numero_documento: str = ""
    revisao: str = "Rev. 0"
    data: Optional[datetime] = None
    elaborado_por: str = ""
    verificado_por: str = ""
    aprovado_por: str = ""
    responsavel_tecnico: str = ""
    crea: str = ""
    situacao: str = "rascunho"

    @model_validator(mode="after")
    def valida_uf_e_situacao(self):
        if self.uf:
            uf = self.uf.strip().upper()
            if uf not in UFS_VALIDAS:
                raise ValueError(f'UF "{self.uf}" inválida — use a sigla de 2 letras de um estado brasileiro.')
            self.uf = uf
        if self.situacao not in ("rascunho", "emitido"):
            raise ValueError('situacao deve ser "rascunho" ou "emitido"')
        return self


class MemorialSdaiOut(MemorialSdaiIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    projeto_id: int
    data_criacao: datetime
    data_atualizacao: datetime


class MemorialSdaiRevisaoIn(BaseModel):
    revisao: str
    data: Optional[datetime] = None
    por: str = ""
    emissao: str = ""
    aprovacao: Optional[str] = None
    descricao: str = ""


class MemorialSdaiRevisaoOut(MemorialSdaiRevisaoIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    data_criacao: datetime


class NormaBibliotecaIn(BaseModel):
    orgao: str
    codigo: Optional[str] = None
    ano: Optional[str] = None
    titulo: Optional[str] = None
    ordem: int = 0
    ativo: bool = True


class NormaBibliotecaOut(NormaBibliotecaIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class MemorialSdaiNormaIn(BaseModel):
    norma_biblioteca_id: Optional[int] = None
    orgao: str
    codigo: Optional[str] = None
    ano: Optional[str] = None
    titulo: Optional[str] = None
    ordem: int = 0


class MemorialSdaiNormaOut(MemorialSdaiNormaIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class MemorialSdaiDocumentoIn(BaseModel):
    chave: Optional[str] = None
    titulo: Optional[str] = None
    descricao: Optional[str] = None
    ordem: int = 0
    selecionado: bool = True

    @model_validator(mode="after")
    def exige_chave_ou_titulo(self):
        if not (self.chave or "").strip() and not (self.titulo or "").strip():
            raise ValueError("Informe `chave` (documento do checklist) ou `titulo` (documento extra).")
        return self


class MemorialSdaiDocumentoOut(MemorialSdaiDocumentoIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class MemorialSdaiSolucaoIn(BaseModel):
    chave: str


class MemorialSdaiSolucaoOut(MemorialSdaiSolucaoIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SubstituirListaNormas(BaseModel):
    """Substitui de uma vez todas as normas selecionadas do memorial, na
    ordem dada pelo usuário no assistente (Etapa 2)."""
    normas: list[MemorialSdaiNormaIn] = []


class SubstituirListaDocumentos(BaseModel):
    documentos: list[MemorialSdaiDocumentoIn] = []


class SubstituirListaSolucoes(BaseModel):
    solucoes: list[str] = Field(default_factory=list)


class DuplicarMemorialIn(BaseModel):
    projeto_id_destino: int


class PreviaOut(BaseModel):
    bloqueantes: list[str]
    avisos: list[str]
    removidos: list[str]
    mantidos: list[str]
    titulos_nao_encontrados: list[str] = []
