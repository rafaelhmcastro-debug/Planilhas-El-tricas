"""modulo memorial descritivo SDAI

Revision ID: 2ee6a75f04c5
Revises: 34c7412a5a6e
Create Date: 2026-12-11 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2ee6a75f04c5'
down_revision: Union[str, Sequence[str], None] = '34c7412a5a6e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('memoriais_sdai',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('projeto_id', sa.Integer(), nullable=False),
    sa.Column('cliente', sa.String(), nullable=False),
    sa.Column('municipio', sa.String(), nullable=False),
    sa.Column('uf', sa.String(length=2), nullable=False),
    sa.Column('empreendimento', sa.String(), nullable=False),
    sa.Column('numero_documento', sa.String(), nullable=False),
    sa.Column('revisao', sa.String(), nullable=False),
    sa.Column('data', sa.DateTime(), nullable=True),
    sa.Column('elaborado_por', sa.String(), nullable=False),
    sa.Column('verificado_por', sa.String(), nullable=False),
    sa.Column('aprovado_por', sa.String(), nullable=False),
    sa.Column('responsavel_tecnico', sa.String(), nullable=False),
    sa.Column('crea', sa.String(), nullable=False),
    sa.Column('situacao', sa.String(), nullable=False),
    sa.Column('data_criacao', sa.DateTime(), nullable=True),
    sa.Column('data_atualizacao', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['projeto_id'], ['projetos.id'], ),
    sa.PrimaryKeyConstraint('id')
    )

    op.create_table('normas_biblioteca',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('orgao', sa.String(), nullable=False),
    sa.Column('codigo', sa.String(), nullable=True),
    sa.Column('ano', sa.String(), nullable=True),
    sa.Column('titulo', sa.String(), nullable=True),
    sa.Column('ordem', sa.Integer(), nullable=False),
    sa.Column('ativo', sa.Boolean(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('normas_biblioteca', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_normas_biblioteca_orgao'), ['orgao'], unique=False)

    op.create_table('memoriais_sdai_revisoes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('memorial_id', sa.Integer(), nullable=False),
    sa.Column('revisao', sa.String(), nullable=False),
    sa.Column('data', sa.DateTime(), nullable=True),
    sa.Column('por', sa.String(), nullable=False),
    sa.Column('emissao', sa.String(), nullable=False),
    sa.Column('aprovacao', sa.String(), nullable=True),
    sa.Column('descricao', sa.Text(), nullable=False),
    sa.Column('data_criacao', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['memorial_id'], ['memoriais_sdai.id'], ),
    sa.PrimaryKeyConstraint('id')
    )

    op.create_table('memoriais_sdai_normas',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('memorial_id', sa.Integer(), nullable=False),
    sa.Column('norma_biblioteca_id', sa.Integer(), nullable=True),
    sa.Column('orgao', sa.String(), nullable=False),
    sa.Column('codigo', sa.String(), nullable=True),
    sa.Column('ano', sa.String(), nullable=True),
    sa.Column('titulo', sa.String(), nullable=True),
    sa.Column('ordem', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['memorial_id'], ['memoriais_sdai.id'], ),
    sa.ForeignKeyConstraint(['norma_biblioteca_id'], ['normas_biblioteca.id'], ),
    sa.PrimaryKeyConstraint('id')
    )

    op.create_table('memoriais_sdai_documentos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('memorial_id', sa.Integer(), nullable=False),
    sa.Column('chave', sa.String(), nullable=True),
    sa.Column('titulo', sa.String(), nullable=True),
    sa.Column('descricao', sa.Text(), nullable=True),
    sa.Column('ordem', sa.Integer(), nullable=False),
    sa.Column('selecionado', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['memorial_id'], ['memoriais_sdai.id'], ),
    sa.PrimaryKeyConstraint('id')
    )

    op.create_table('memoriais_sdai_solucoes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('memorial_id', sa.Integer(), nullable=False),
    sa.Column('chave', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['memorial_id'], ['memoriais_sdai.id'], ),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('memoriais_sdai_solucoes')
    op.drop_table('memoriais_sdai_documentos')
    op.drop_table('memoriais_sdai_normas')
    op.drop_table('memoriais_sdai_revisoes')
    with op.batch_alter_table('normas_biblioteca', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_normas_biblioteca_orgao'))

    op.drop_table('normas_biblioteca')
    op.drop_table('memoriais_sdai')
