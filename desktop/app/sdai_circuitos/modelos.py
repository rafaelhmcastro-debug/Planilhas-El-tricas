import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import relationship

from ..models import Base


class SdaiDiagrama(Base):
    """Diagrama trifilar de SDAI (circuitos SLC/NAC) vinculado a um projeto —
    cadastro próprio, independente do Memorial Descritivo SDAI. Um projeto
    pode ter mais de um diagrama (ex.: revisões, ou duplicado de outro
    projeto)."""
    __tablename__ = "sdai_diagramas"

    id = Column(Integer, primary_key=True)
    projeto_id = Column(Integer, ForeignKey("projetos.id"), nullable=False)

    # Campos da aba "Projeto" da planilha do sdai_diagrama (ver app/sdai_diagrama/dados.py CAMPOS_PROJETO).
    tecnologia = Column(String, nullable=False, default="NFS-320")
    tag_painel = Column(String, nullable=False, default="CAI-01")  # identifica a central no desenho/carimbo
    cliente = Column(String, nullable=False, default="")
    obra_1 = Column(String, nullable=False, default="")
    obra_2 = Column(String, nullable=False, default="")
    obra_3 = Column(String, nullable=False, default="")
    titulo1 = Column(String, nullable=False, default="SISTEMA DE DETECÇÃO E ALARME DE INCÊNDIO - SDAI")
    titulo2 = Column(String, nullable=False, default="DIAGRAMA TRIFILAR DE INTERLIGAÇÃO")
    documento = Column(String, nullable=False, default="")
    num_tipo = Column(String, nullable=False, default="DT")
    num_discip = Column(String, nullable=False, default="EI")
    num_projeto = Column(String, nullable=False, default="0000-00-0000")
    num_seq = Column(String, nullable=False, default="001")
    rev = Column(String, nullable=False, default="0")
    projetista = Column(String, nullable=False, default="")
    escala = Column(String, nullable=False, default="S/E")

    situacao = Column(String, nullable=False, default="rascunho")  # rascunho ou emitido
    data_criacao = Column(DateTime, default=datetime.utcnow)
    data_atualizacao = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    projeto = relationship("Projeto")
    revisoes = relationship("SdaiRevisao", cascade="all, delete-orphan", back_populates="diagrama",
                             order_by="SdaiRevisao.ordem")
    areas = relationship("SdaiArea", cascade="all, delete-orphan", back_populates="diagrama",
                          order_by="SdaiArea.ordem")
    zonas_alarme = relationship("SdaiZonaAlarme", cascade="all, delete-orphan", back_populates="diagrama",
                                 order_by="SdaiZonaAlarme.ordem")
    lacos = relationship("SdaiLacoConfig", cascade="all, delete-orphan", back_populates="diagrama",
                          order_by="SdaiLacoConfig.laco")
    dispositivos_slc = relationship("SdaiSlcDispositivo", cascade="all, delete-orphan", back_populates="diagrama",
                                     order_by="SdaiSlcDispositivo.ordem")
    circuitos = relationship("SdaiCircuito", cascade="all, delete-orphan", back_populates="diagrama",
                              order_by="SdaiCircuito.ordem")
    saidas_modulo = relationship("SdaiSaidaModulo", cascade="all, delete-orphan", back_populates="diagrama",
                                  order_by="SdaiSaidaModulo.ordem")
    causa_efeito = relationship("SdaiCausaEfeito", cascade="all, delete-orphan", back_populates="diagrama",
                                 uselist=False)


class SdaiRevisao(Base):
    """Histórico de revisões — alimenta a tabela de revisões do carimbo PREVENT."""
    __tablename__ = "sdai_revisoes"

    id = Column(Integer, primary_key=True)
    diagrama_id = Column(Integer, ForeignKey("sdai_diagramas.id"), nullable=False)
    rev = Column(String, nullable=False)
    te = Column(String, nullable=False, default="")
    descricao = Column(Text, nullable=False, default="")
    des = Column(String, nullable=False, default="")
    proj = Column(String, nullable=False, default="")
    ver = Column(String, nullable=False, default="")
    apr = Column(String, nullable=False, default="")
    data = Column(String, nullable=False, default="")
    ordem = Column(Integer, nullable=False, default=0)

    diagrama = relationship("SdaiDiagrama", back_populates="revisoes")


class SdaiArea(Base):
    """Local de instalação (aba "Locais" da planilha do sdai_diagrama — rótulo visível no
    desenho/tela, era "Área"). Nome da classe/tabela/FK mantido (`SdaiArea`/`sdai_areas`/
    `area_codigo`, referenciado por circuitos, dispositivos SLC e avisadores) — renomear isso
    puxaria uma migração de FK por todo o módulo, sem ganho nenhum pro usuário final; só o
    rótulo apresentado mudou. `zona_deteccao`/`zona_alarme` são códigos livres que agrupam
    locais — ver app/sdai_diagrama/normas.py pros limites validados sobre eles."""
    __tablename__ = "sdai_areas"
    __table_args__ = (UniqueConstraint("diagrama_id", "codigo", name="uq_sdai_area_codigo"),)

    id = Column(Integer, primary_key=True)
    diagrama_id = Column(Integer, ForeignKey("sdai_diagramas.id"), nullable=False)
    codigo = Column(String, nullable=False)
    linha1 = Column(String, nullable=False, default="")
    linha2 = Column(String, nullable=False, default="")
    pavimento = Column(String, nullable=False, default="")
    area_m2 = Column(Float, nullable=True)
    maior_dimensao_m = Column(Float, nullable=True)
    zona_deteccao = Column(String, nullable=False, default="")
    zona_alarme = Column(String, nullable=False, default="")
    ordem = Column(Integer, nullable=False, default=0)

    diagrama = relationship("SdaiDiagrama", back_populates="areas")


class SdaiZonaAlarme(Base):
    """Zona de alarme (aba "ZonasAlarme") — pode atender vários locais/zonas de detecção."""
    __tablename__ = "sdai_zonas_alarme"
    __table_args__ = (UniqueConstraint("diagrama_id", "codigo", name="uq_sdai_zona_alarme_codigo"),)

    id = Column(Integer, primary_key=True)
    diagrama_id = Column(Integer, ForeignKey("sdai_diagramas.id"), nullable=False)
    codigo = Column(String, nullable=False)
    descricao = Column(String, nullable=False, default="")
    ordem = Column(Integer, nullable=False, default=0)

    diagrama = relationship("SdaiDiagrama", back_populates="zonas_alarme")


class SdaiLacoConfig(Base):
    """Configuração elétrica de um laço SLC (classe, bitola, limites de
    fábrica) — não existe na planilha do sdai_diagrama (que só sabe o número
    do laço pela coluna "Laço" da aba SLC); criada aqui especificamente para
    o cálculo de impedância."""
    __tablename__ = "sdai_lacos_config"
    __table_args__ = (UniqueConstraint("diagrama_id", "laco", name="uq_sdai_laco_numero"),)

    id = Column(Integer, primary_key=True)
    diagrama_id = Column(Integer, ForeignKey("sdai_diagramas.id"), nullable=False)
    laco = Column(Integer, nullable=False, default=1)
    tag_painel = Column(String, nullable=True)  # override por laço (futuro: múltiplas centrais) - None = usa o do diagrama
    classe = Column(String, nullable=False, default="B")  # A, B, X ou W
    secao_mm2 = Column(Float, nullable=False, default=1.5)
    distancia_retorno_m = Column(Float, nullable=True)  # só classe A — None = usa a soma da ida (ver core.sdai_eletrica)
    resistencia_max_ohm = Column(Float, nullable=True, default=50.0)       # [VERIFICAR fabricante]
    comprimento_max_m = Column(Float, nullable=True, default=3810.0)       # [VERIFICAR fabricante]
    capacitancia_pf_m = Column(Float, nullable=True)
    capacitancia_max_uf = Column(Float, nullable=True, default=0.5)        # [VERIFICAR fabricante]

    diagrama = relationship("SdaiDiagrama", back_populates="lacos")


class SdaiSlcDispositivo(Base):
    """Dispositivo do laço SLC (aba "SLC") — mesmas colunas da planilha mais
    `ramal`/`distancia_anterior_m`, novos, só para o cálculo de impedância."""
    __tablename__ = "sdai_slc_dispositivos"

    id = Column(Integer, primary_key=True)
    # identidade estável do dispositivo: a tag muda quando o endereço automático é recalculado
    # (inserção/remoção/reordenação/troca de tipo), então NAC de módulo e causa-efeito referenciam
    # este id, nunca a tag (ver catalogo.atribuir_enderecos_e_tags e routers/sdai_circuitos.py).
    id_interno = Column(String, nullable=False, default=lambda: str(uuid.uuid4()), unique=True)
    diagrama_id = Column(Integer, ForeignKey("sdai_diagramas.id"), nullable=False)
    laco = Column(Integer, nullable=False, default=1)
    sequencia = Column(Integer, nullable=False, default=0)
    tipo = Column(String, nullable=False)  # DF, DT, AM, MM, MC, MR, ISO
    numero_endereco = Column(Integer, nullable=True)
    endereco_fixado = Column(Boolean, nullable=False, default=False)  # mantém o nº digitado (ampliação de sistema)
    tag = Column(String, nullable=False, default="")
    area_codigo = Column(String, nullable=False, default="")
    modelo = Column(String, nullable=False, default="")
    campo_codigo = Column(String, nullable=False, default="")
    campo_descricao = Column(String, nullable=False, default="")
    evento = Column(String, nullable=False, default="")  # só MM (item 8); vazio = "Alarme" (ver catalogo.EVENTO_PADRAO_MM)
    ramal = Column(String, nullable=False, default="principal")  # só relevante em classe B (T-tap)
    distancia_anterior_m = Column(Float, nullable=False, default=0.0)
    ordem = Column(Integer, nullable=False, default=0)

    diagrama = relationship("SdaiDiagrama", back_populates="dispositivos_slc")


class SdaiCircuito(Base):
    """Circuito NAC (aba "Circuitos") — origem é "NAC1".."NAC4" da central ou
    a tag de um módulo MC do laço."""
    __tablename__ = "sdai_circuitos_nac"

    id = Column(Integer, primary_key=True)
    diagrama_id = Column(Integer, ForeignKey("sdai_diagramas.id"), nullable=False)
    nome_circuito = Column(String, nullable=False)
    origem = Column(String, nullable=False, default="")  # "NAC1".."NAC4" OU cache da tag atual do módulo (ver origem_dispositivo_id)
    origem_dispositivo_id = Column(String, ForeignKey("sdai_slc_dispositivos.id_interno"), nullable=True)
    area_codigo = Column(String, nullable=False, default="")
    elr = Column(String, nullable=False, default="")
    classe = Column(String, nullable=False, default="B")
    secao_mm2 = Column(Float, nullable=False, default=1.5)
    tensao_nominal_v = Column(Float, nullable=False, default=24.0)
    queda_admissivel_pct = Column(Float, nullable=False, default=10.0)
    corrente_max_central_a = Column(Float, nullable=True, default=1.5)         # [VERIFICAR Tabela 1 do manual]
    resistencia_max_central_ohm = Column(Float, nullable=True, default=20.0)   # [VERIFICAR Tabela 1 do manual]
    funcao = Column(String, nullable=False, default="")  # saída da matriz de causa e efeito (item 8): Evacuação/Alerta/Abandono de supressão
    zonas_alarme = Column(String, nullable=False, default="")  # códigos separados por vírgula (ver catalogo.FUNCOES_NAC)
    ordem = Column(Integer, nullable=False, default=0)

    diagrama = relationship("SdaiDiagrama", back_populates="circuitos")
    avisadores = relationship("SdaiAvisador", cascade="all, delete-orphan", back_populates="circuito",
                               order_by="SdaiAvisador.sequencia")


class SdaiSaidaModulo(Base):
    """MR/MC usado como saída própria da matriz de causa e efeito (item 8), além de (ou em vez
    de) ser origem de um circuito NAC — aponta pro id_interno do dispositivo, igual à origem de
    um circuito NAC de módulo, pra sobreviver a reordenação/recálculo de tag (ver SdaiCircuito e
    catalogo.atribuir_enderecos_e_tags)."""
    __tablename__ = "sdai_saidas_modulo"
    __table_args__ = (UniqueConstraint("diagrama_id", "dispositivo_id", name="uq_sdai_saida_modulo_dispositivo"),)

    id = Column(Integer, primary_key=True)
    diagrama_id = Column(Integer, ForeignKey("sdai_diagramas.id"), nullable=False)
    dispositivo_id = Column(String, ForeignKey("sdai_slc_dispositivos.id_interno"), nullable=False)
    funcao = Column(String, nullable=False, default="")  # ver catalogo.FUNCOES_MODULO
    zonas_alarme = Column(String, nullable=False, default="")
    ordem = Column(Integer, nullable=False, default=0)

    diagrama = relationship("SdaiDiagrama", back_populates="saidas_modulo")


class SdaiAvisador(Base):
    """Avisador audiovisual de um circuito NAC (aba "Avisadores") — mesmas
    colunas da planilha mais `distancia_anterior_m`/`corrente_alarme_a`/
    `tensao_minima_dispositivo_v`, novos, só para o cálculo de queda de
    tensão."""
    __tablename__ = "sdai_avisadores"

    id = Column(Integer, primary_key=True)
    circuito_id = Column(Integer, ForeignKey("sdai_circuitos_nac.id"), nullable=False)
    sequencia = Column(Integer, nullable=False, default=0)
    tag = Column(String, nullable=False, default="")
    area_codigo = Column(String, nullable=False, default="")
    modelo = Column(String, nullable=False, default="P2RL")
    distancia_anterior_m = Column(Float, nullable=False, default=0.0)
    corrente_alarme_a = Column(Float, nullable=False, default=0.0)            # na tensão MÍNIMA de operação (folha de dados)
    tensao_minima_dispositivo_v = Column(Float, nullable=False, default=16.0)  # [VERIFICAR folha de dados]

    circuito = relationship("SdaiCircuito", back_populates="avisadores")


class SdaiCausaEfeito(Base):
    """Matriz de causa e efeito (item 8) — CALCULADA a partir dos dados (locais/zonas,
    dispositivos, circuitos, SdaiSaidaModulo), não mais editada livremente. Este blob JSON
    guarda só as duas partes que continuam editáveis pelo usuário:
    `{"regras": {funcao: [eventos]}, "manual": {"entrada|saida": true/false}}` — `regras` é a
    tabela função->eventos (vazio = usa catalogo.REGRAS_CAUSA_EFEITO_PADRAO); `manual` é o
    ajuste por célula que sobrepõe o valor automático (ver routers/sdai_circuitos.py,
    calcular_causa_efeito, que monta a matriz final a partir disto + do resto do diagrama)."""
    __tablename__ = "sdai_causa_efeito"

    id = Column(Integer, primary_key=True)
    diagrama_id = Column(Integer, ForeignKey("sdai_diagramas.id"), nullable=False, unique=True)
    dados = Column(Text, nullable=False, default="{}")

    diagrama = relationship("SdaiDiagrama", back_populates="causa_efeito")
