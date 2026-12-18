from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# --------------------------------------------------------------------------- Diagrama
class SdaiDiagramaIn(BaseModel):
    tecnologia: str = "NFS-320"
    tag_painel: str = "CAI-01"
    cliente: str = ""
    obra_1: str = ""
    obra_2: str = ""
    obra_3: str = ""
    titulo1: str = "SISTEMA DE DETECÇÃO E ALARME DE INCÊNDIO - SDAI"
    titulo2: str = "DIAGRAMA TRIFILAR DE INTERLIGAÇÃO"
    documento: str = ""
    num_tipo: str = "DT"
    num_discip: str = "EI"
    num_projeto: str = "0000-00-0000"
    num_seq: str = "001"
    rev: str = "0"
    projetista: str = ""
    escala: str = "S/E"
    situacao: str = "rascunho"


# --------------------------------------------------------------------------- Revisão
class SdaiRevisaoIn(BaseModel):
    rev: str
    te: str = ""
    descricao: str = ""
    des: str = ""
    proj: str = ""
    ver: str = ""
    apr: str = ""
    data: str = ""
    ordem: int = 0


class SdaiRevisaoOut(SdaiRevisaoIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SubstituirListaRevisoes(BaseModel):
    revisoes: list[SdaiRevisaoIn] = Field(default_factory=list)


# --------------------------------------------------------------------------- Área
class SdaiAreaIn(BaseModel):
    codigo: str
    linha1: str = ""
    linha2: str = ""
    ordem: int = 0


class SdaiAreaOut(SdaiAreaIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SubstituirListaAreas(BaseModel):
    areas: list[SdaiAreaIn] = Field(default_factory=list)


# --------------------------------------------------------------------------- Laço (config elétrica)
class SdaiLacoConfigIn(BaseModel):
    laco: int = 1
    tag_painel: Optional[str] = None  # None = usa o tag_painel do diagrama (override futuro p/ múltiplas centrais)
    classe: str = "B"
    secao_mm2: float = 1.5
    distancia_retorno_m: Optional[float] = None
    resistencia_max_ohm: Optional[float] = 50.0
    comprimento_max_m: Optional[float] = 3810.0
    capacitancia_pf_m: Optional[float] = None
    capacitancia_max_uf: Optional[float] = 0.5


class SdaiLacoConfigOut(SdaiLacoConfigIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SubstituirListaLacos(BaseModel):
    lacos: list[SdaiLacoConfigIn] = Field(default_factory=list)


# --------------------------------------------------------------------------- Dispositivo SLC
class SdaiSlcDispositivoIn(BaseModel):
    id_interno: Optional[str] = None  # None = dispositivo novo (backend atribui); existente = preservar identidade
    laco: int = 1
    sequencia: int = 0
    tipo: str
    numero_endereco: Optional[int] = None  # só usado quando endereco_fixado=True; senão é recalculado (ver router)
    endereco_fixado: bool = False
    tag: str = ""
    area_codigo: str = ""
    modelo: str = ""
    campo_codigo: str = ""
    campo_descricao: str = ""
    ramal: str = "principal"
    distancia_anterior_m: float = 0.0
    ordem: int = 0


class SdaiSlcDispositivoOut(SdaiSlcDispositivoIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SubstituirListaDispositivosSlc(BaseModel):
    dispositivos: list[SdaiSlcDispositivoIn] = Field(default_factory=list)


# --------------------------------------------------------------------------- Avisador
class SdaiAvisadorIn(BaseModel):
    sequencia: int = 0
    tag: str = ""
    area_codigo: str = ""
    modelo: str = "P2RL"
    distancia_anterior_m: float = 0.0
    corrente_alarme_a: float = 0.0
    tensao_minima_dispositivo_v: float = 16.0


class SdaiAvisadorOut(SdaiAvisadorIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    circuito_id: int


class SubstituirListaAvisadores(BaseModel):
    avisadores: list[SdaiAvisadorIn] = Field(default_factory=list)


# --------------------------------------------------------------------------- Circuito NAC
class SdaiCircuitoIn(BaseModel):
    nome_circuito: str
    origem: str = ""  # "NAC1".."NAC4" OU, quando origem_dispositivo_id é informado, só um cache (o router recalcula)
    origem_dispositivo_id: Optional[str] = None  # id_interno do módulo de controle (MC) de origem, quando NAC de módulo
    area_codigo: str = ""
    elr: str = ""
    classe: str = "B"
    secao_mm2: float = 1.5
    tensao_nominal_v: float = 24.0
    queda_admissivel_pct: float = 10.0
    corrente_max_central_a: Optional[float] = 1.5
    resistencia_max_central_ohm: Optional[float] = 20.0
    ordem: int = 0


class SdaiCircuitoOut(SdaiCircuitoIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    avisadores: list[SdaiAvisadorOut] = []


class SubstituirListaCircuitos(BaseModel):
    circuitos: list[SdaiCircuitoIn] = Field(default_factory=list)


# --------------------------------------------------------------------------- Diagrama (com coleções aninhadas)
# Definida aqui embaixo (não logo após `SdaiDiagramaIn`) porque depende dos
# schemas `*Out` das coleções aninhadas, já declarados acima — mesmo padrão
# de "GET devolve tudo aninhado" usado pelo memorial_sdai (`memorial.normas`/
# `.documentos`/`.solucoes` no objeto principal, sem endpoint de listagem
# próprio para cada coleção).
class SdaiDiagramaOut(SdaiDiagramaIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    projeto_id: int
    revisoes: list[SdaiRevisaoOut] = []
    areas: list[SdaiAreaOut] = []
    lacos: list[SdaiLacoConfigOut] = []
    dispositivos_slc: list[SdaiSlcDispositivoOut] = []
    circuitos: list[SdaiCircuitoOut] = []


# --------------------------------------------------------------------------- Causa e efeito
class EntradaCausaEfeito(BaseModel):
    """Uma linha (entrada) da matriz. `dispositivo_id` é o `id_interno` de um SdaiSlcDispositivo
    quando a entrada referencia um dispositivo do laço (a tela mostra a tag ATUAL, resolvida a
    partir deste id — nunca guardar a tag aqui, que muda quando o endereço é recalculado);
    `rotulo_livre` é o texto da entrada (complementa a tag do dispositivo, ou é a entrada inteira
    quando não há dispositivo associado, ex. "Botoeira de alarme manual")."""
    dispositivo_id: Optional[str] = None
    rotulo_livre: str = ""


class CausaEfeitoDados(BaseModel):
    entradas: list[EntradaCausaEfeito] = Field(default_factory=list)
    saidas: list[str] = Field(default_factory=list)
    marcas: dict[str, bool] = Field(default_factory=dict)   # chave "i,j" (índice da entrada, índice da saída)

    @field_validator("entradas", mode="before")
    @classmethod
    def _aceitar_entradas_antigas_em_texto(cls, v):
        """Compatibilidade com dados gravados antes desta mudança (`entradas` era list[str])."""
        if not isinstance(v, list):
            return v
        return [{"dispositivo_id": None, "rotulo_livre": item} if isinstance(item, str) else item for item in v]


# --------------------------------------------------------------------------- Importação/exportação de planilha
class ImportarPlanilhaOut(BaseModel):
    erros: list[str] = []
    avisos: list[str] = []
    importado: bool = False
    num_areas: int = 0
    num_dispositivos_slc: int = 0
    num_circuitos: int = 0
    num_avisadores: int = 0


# --------------------------------------------------------------------------- Resultados dos cálculos (mirror de core.sdai_eletrica)
class PassoMemoriaOut(BaseModel):
    titulo: str
    linhas: list[str]
    resultado: Optional[str] = None
    referencia: Optional[str] = None


class ResultadoTrechoNacOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    tag: str
    distancia_m: float
    corrente_a: float
    resistencia_trecho_ohm: float
    queda_trecho_v: float
    queda_acumulada_v: float
    tensao_remanescente_v: float


class ResultadoNacOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    trechos: list[ResultadoTrechoNacOut] = []
    corrente_total_a: float = 0.0
    resistencia_total_ohm: float = 0.0
    queda_total_v: float = 0.0
    queda_total_pct: float = 0.0
    queda_admissivel_pct: float = 10.0
    atende_queda_memorial: bool = True
    tensao_remanescente_minima_v: float = 0.0
    dispositivo_tensao_critica: Optional[str] = None
    atende_tensao_nfpa: bool = True
    atende_corrente_central: Optional[bool] = None
    atende_resistencia_central: Optional[bool] = None


class CalculoNacCircuitoOut(BaseModel):
    circuito_id: int
    nome_circuito: str
    resultado: ResultadoNacOut
    memoria: list[PassoMemoriaOut]


class ResultadoRamalSlcOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    ramal: str
    distancia_total_m: float
    resistencia_ohm: float
    atende_resistencia: Optional[bool] = None
    atende_comprimento: Optional[bool] = None


class ResultadoSlcOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    classe: str = "B"
    ramais: list[ResultadoRamalSlcOut] = []
    distancia_ida_m: float = 0.0
    distancia_retorno_m: float = 0.0
    resistencia_total_ohm: float = 0.0
    capacitancia_total_uf: Optional[float] = None
    resistencia_max_ohm: Optional[float] = None
    atende_resistencia: Optional[bool] = None
    comprimento_max_m: Optional[float] = None
    atende_comprimento: Optional[bool] = None
    capacitancia_max_uf: Optional[float] = None
    atende_capacitancia: Optional[bool] = None


class CalculoSlcLacoOut(BaseModel):
    laco: int
    resultado: ResultadoSlcOut
    memoria: list[PassoMemoriaOut]


class DuplicarDiagramaIn(BaseModel):
    projeto_id_destino: int
