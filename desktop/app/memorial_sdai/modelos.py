from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship

from ..models import Base


class MemorialSdai(Base):
    """Memorial Descritivo de Sistema de Detecção e Alarme de Incêndio (SDAI) vinculado a um projeto."""
    __tablename__ = "memoriais_sdai"

    id = Column(Integer, primary_key=True)
    projeto_id = Column(Integer, ForeignKey("projetos.id"), nullable=False)

    # Campos {{campo}} do modelo — ver gerador.campos_do_memorial().
    cliente = Column(String, nullable=False, default="")
    municipio = Column(String, nullable=False, default="")
    uf = Column(String(2), nullable=False, default="")
    empreendimento = Column(String, nullable=False, default="")
    numero_documento = Column(String, nullable=False, default="")
    revisao = Column(String, nullable=False, default="Rev. 0")
    data = Column(DateTime, nullable=True)
    elaborado_por = Column(String, nullable=False, default="")
    verificado_por = Column(String, nullable=False, default="")
    aprovado_por = Column(String, nullable=False, default="")
    responsavel_tecnico = Column(String, nullable=False, default="")
    crea = Column(String, nullable=False, default="")

    situacao = Column(String, nullable=False, default="rascunho")  # rascunho ou emitido
    data_criacao = Column(DateTime, default=datetime.utcnow)
    data_atualizacao = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    projeto = relationship("Projeto")
    revisoes = relationship("MemorialSdaiRevisao", cascade="all, delete-orphan", back_populates="memorial", order_by="MemorialSdaiRevisao.data_criacao")
    normas = relationship("MemorialSdaiNorma", cascade="all, delete-orphan", back_populates="memorial", order_by="MemorialSdaiNorma.ordem")
    documentos = relationship("MemorialSdaiDocumento", cascade="all, delete-orphan", back_populates="memorial", order_by="MemorialSdaiDocumento.ordem")
    solucoes = relationship("MemorialSdaiSolucao", cascade="all, delete-orphan", back_populates="memorial")


class MemorialSdaiRevisao(Base):
    """Histórico de revisões emitidas de um memorial SDAI."""
    __tablename__ = "memoriais_sdai_revisoes"

    id = Column(Integer, primary_key=True)
    memorial_id = Column(Integer, ForeignKey("memoriais_sdai.id"), nullable=False)
    revisao = Column(String, nullable=False)
    data = Column(DateTime, nullable=True)  # data da própria revisão (alimenta a tabela de revisões da capa) — pode ser retroativa, por isso separada de data_criacao
    por = Column(String, nullable=False, default="")
    emissao = Column(String, nullable=False, default="")   # ex.: "Emitido para aprovação"
    aprovacao = Column(String, nullable=True)
    descricao = Column(Text, nullable=False, default="")
    data_criacao = Column(DateTime, default=datetime.utcnow)

    memorial = relationship("MemorialSdai", back_populates="revisoes")


class NormaBiblioteca(Base):
    """Biblioteca global de normas/órgãos normativos disponíveis para compor o
    capítulo DOCUMENTOS DE REFERÊNCIA — catálogo compartilhado entre todos os
    memoriais, semeado por `app/seed.py` a partir de `seed/normas_biblioteca.json`
    (ver `seed/README.md`)."""
    __tablename__ = "normas_biblioteca"

    id = Column(Integer, primary_key=True)
    orgao = Column(String, nullable=False, index=True)
    codigo = Column(String, nullable=True)
    ano = Column(String, nullable=True)
    titulo = Column(String, nullable=True)
    ordem = Column(Integer, nullable=False, default=0)
    ativo = Column(Boolean, nullable=False, default=True)


class MemorialSdaiNorma(Base):
    """Norma selecionada para um memorial — cópia (snapshot) dos dados da
    biblioteca no momento da seleção, pra uma futura edição da biblioteca não
    alterar memoriais já emitidos; `norma_biblioteca_id` é nulo quando a norma
    foi digitada à mão (fora da biblioteca)."""
    __tablename__ = "memoriais_sdai_normas"

    id = Column(Integer, primary_key=True)
    memorial_id = Column(Integer, ForeignKey("memoriais_sdai.id"), nullable=False)
    norma_biblioteca_id = Column(Integer, ForeignKey("normas_biblioteca.id"), nullable=True)

    orgao = Column(String, nullable=False)
    codigo = Column(String, nullable=True)
    ano = Column(String, nullable=True)
    titulo = Column(String, nullable=True)
    ordem = Column(Integer, nullable=False, default=0)

    memorial = relationship("MemorialSdai", back_populates="normas")
    norma_biblioteca = relationship("NormaBiblioteca")


class MemorialSdaiDocumento(Base):
    """Item do checklist de DOCUMENTAÇÃO DE PROJETO: ou uma chave fixa da
    seção `regras_documento` de `memorial_sdai_mapa.json` (`chave` não nulo),
    ou um documento extra digitado pelo usuário (`chave` nulo, com `titulo`/
    `descricao` próprios) — vira um subcapítulo novo no mesmo capítulo."""
    __tablename__ = "memoriais_sdai_documentos"

    id = Column(Integer, primary_key=True)
    memorial_id = Column(Integer, ForeignKey("memoriais_sdai.id"), nullable=False)
    chave = Column(String, nullable=True)
    titulo = Column(String, nullable=True)      # só para documento extra (chave nula)
    descricao = Column(Text, nullable=True)      # idem
    ordem = Column(Integer, nullable=False, default=0)
    selecionado = Column(Boolean, nullable=False, default=True)

    memorial = relationship("MemorialSdai", back_populates="documentos")


class MemorialSdaiSolucao(Base):
    """Solução de projeto selecionada (chave das seções `regras_titulo`/
    `derivadas` de `memorial_sdai_mapa.json`) — define quais capítulos e
    marcadores `[[SE:]]` permanecem no memorial gerado."""
    __tablename__ = "memoriais_sdai_solucoes"

    id = Column(Integer, primary_key=True)
    memorial_id = Column(Integer, ForeignKey("memoriais_sdai.id"), nullable=False)
    chave = Column(String, nullable=False)

    memorial = relationship("MemorialSdai", back_populates="solucoes")
