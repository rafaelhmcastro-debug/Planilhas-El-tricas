"""modulo circuitos SDAI

Revision ID: 7a3f9c21e5b4
Revises: 2ee6a75f04c5
Create Date: 2026-12-16 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7a3f9c21e5b4'
down_revision: Union[str, Sequence[str], None] = '2ee6a75f04c5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('sdai_diagramas',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('projeto_id', sa.Integer(), nullable=False),
    sa.Column('tecnologia', sa.String(), nullable=False),
    sa.Column('cliente', sa.String(), nullable=False),
    sa.Column('obra_1', sa.String(), nullable=False),
    sa.Column('obra_2', sa.String(), nullable=False),
    sa.Column('obra_3', sa.String(), nullable=False),
    sa.Column('titulo1', sa.String(), nullable=False),
    sa.Column('titulo2', sa.String(), nullable=False),
    sa.Column('documento', sa.String(), nullable=False),
    sa.Column('num_tipo', sa.String(), nullable=False),
    sa.Column('num_discip', sa.String(), nullable=False),
    sa.Column('num_projeto', sa.String(), nullable=False),
    sa.Column('num_seq', sa.String(), nullable=False),
    sa.Column('rev', sa.String(), nullable=False),
    sa.Column('projetista', sa.String(), nullable=False),
    sa.Column('escala', sa.String(), nullable=False),
    sa.Column('situacao', sa.String(), nullable=False),
    sa.Column('data_criacao', sa.DateTime(), nullable=True),
    sa.Column('data_atualizacao', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['projeto_id'], ['projetos.id'], ),
    sa.PrimaryKeyConstraint('id')
    )

    op.create_table('sdai_revisoes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('diagrama_id', sa.Integer(), nullable=False),
    sa.Column('rev', sa.String(), nullable=False),
    sa.Column('te', sa.String(), nullable=False),
    sa.Column('descricao', sa.Text(), nullable=False),
    sa.Column('des', sa.String(), nullable=False),
    sa.Column('proj', sa.String(), nullable=False),
    sa.Column('ver', sa.String(), nullable=False),
    sa.Column('apr', sa.String(), nullable=False),
    sa.Column('data', sa.String(), nullable=False),
    sa.Column('ordem', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['diagrama_id'], ['sdai_diagramas.id'], ),
    sa.PrimaryKeyConstraint('id')
    )

    op.create_table('sdai_areas',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('diagrama_id', sa.Integer(), nullable=False),
    sa.Column('codigo', sa.String(), nullable=False),
    sa.Column('linha1', sa.String(), nullable=False),
    sa.Column('linha2', sa.String(), nullable=False),
    sa.Column('ordem', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['diagrama_id'], ['sdai_diagramas.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('diagrama_id', 'codigo', name='uq_sdai_area_codigo')
    )

    op.create_table('sdai_lacos_config',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('diagrama_id', sa.Integer(), nullable=False),
    sa.Column('laco', sa.Integer(), nullable=False),
    sa.Column('classe', sa.String(), nullable=False),
    sa.Column('secao_mm2', sa.Float(), nullable=False),
    sa.Column('distancia_retorno_m', sa.Float(), nullable=True),
    sa.Column('resistencia_max_ohm', sa.Float(), nullable=True),
    sa.Column('comprimento_max_m', sa.Float(), nullable=True),
    sa.Column('capacitancia_pf_m', sa.Float(), nullable=True),
    sa.Column('capacitancia_max_uf', sa.Float(), nullable=True),
    sa.ForeignKeyConstraint(['diagrama_id'], ['sdai_diagramas.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('diagrama_id', 'laco', name='uq_sdai_laco_numero')
    )

    op.create_table('sdai_slc_dispositivos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('diagrama_id', sa.Integer(), nullable=False),
    sa.Column('laco', sa.Integer(), nullable=False),
    sa.Column('sequencia', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.String(), nullable=False),
    sa.Column('numero_endereco', sa.Integer(), nullable=True),
    sa.Column('tag', sa.String(), nullable=False),
    sa.Column('area_codigo', sa.String(), nullable=False),
    sa.Column('modelo', sa.String(), nullable=False),
    sa.Column('campo_codigo', sa.String(), nullable=False),
    sa.Column('campo_descricao', sa.String(), nullable=False),
    sa.Column('ramal', sa.String(), nullable=False),
    sa.Column('distancia_anterior_m', sa.Float(), nullable=False),
    sa.Column('ordem', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['diagrama_id'], ['sdai_diagramas.id'], ),
    sa.PrimaryKeyConstraint('id')
    )

    op.create_table('sdai_circuitos_nac',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('diagrama_id', sa.Integer(), nullable=False),
    sa.Column('nome_circuito', sa.String(), nullable=False),
    sa.Column('origem', sa.String(), nullable=False),
    sa.Column('area_codigo', sa.String(), nullable=False),
    sa.Column('elr', sa.String(), nullable=False),
    sa.Column('classe', sa.String(), nullable=False),
    sa.Column('secao_mm2', sa.Float(), nullable=False),
    sa.Column('tensao_nominal_v', sa.Float(), nullable=False),
    sa.Column('queda_admissivel_pct', sa.Float(), nullable=False),
    sa.Column('corrente_max_central_a', sa.Float(), nullable=True),
    sa.Column('resistencia_max_central_ohm', sa.Float(), nullable=True),
    sa.Column('ordem', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['diagrama_id'], ['sdai_diagramas.id'], ),
    sa.PrimaryKeyConstraint('id')
    )

    op.create_table('sdai_avisadores',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('circuito_id', sa.Integer(), nullable=False),
    sa.Column('sequencia', sa.Integer(), nullable=False),
    sa.Column('tag', sa.String(), nullable=False),
    sa.Column('area_codigo', sa.String(), nullable=False),
    sa.Column('modelo', sa.String(), nullable=False),
    sa.Column('distancia_anterior_m', sa.Float(), nullable=False),
    sa.Column('corrente_alarme_a', sa.Float(), nullable=False),
    sa.Column('tensao_minima_dispositivo_v', sa.Float(), nullable=False),
    sa.ForeignKeyConstraint(['circuito_id'], ['sdai_circuitos_nac.id'], ),
    sa.PrimaryKeyConstraint('id')
    )

    op.create_table('sdai_causa_efeito',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('diagrama_id', sa.Integer(), nullable=False),
    sa.Column('dados', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['diagrama_id'], ['sdai_diagramas.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('diagrama_id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('sdai_causa_efeito')
    op.drop_table('sdai_avisadores')
    op.drop_table('sdai_circuitos_nac')
    op.drop_table('sdai_slc_dispositivos')
    op.drop_table('sdai_lacos_config')
    op.drop_table('sdai_areas')
    op.drop_table('sdai_revisoes')
    op.drop_table('sdai_diagramas')
