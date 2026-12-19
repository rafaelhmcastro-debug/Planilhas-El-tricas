"""locais (area + pavimento/zona) e zonas de alarme - circuitos SDAI

Revision ID: 3f6a9d2c7b1e
Revises: 9b1c6f84e2d7
Create Date: 2026-12-18 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3f6a9d2c7b1e'
down_revision: Union[str, Sequence[str], None] = '9b1c6f84e2d7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('sdai_areas', schema=None) as batch_op:
        batch_op.add_column(sa.Column('pavimento', sa.String(), nullable=False, server_default=''))
        batch_op.add_column(sa.Column('area_m2', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('maior_dimensao_m', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('zona_deteccao', sa.String(), nullable=False, server_default=''))
        batch_op.add_column(sa.Column('zona_alarme', sa.String(), nullable=False, server_default=''))

    op.create_table(
        'sdai_zonas_alarme',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('diagrama_id', sa.Integer(), sa.ForeignKey('sdai_diagramas.id'), nullable=False),
        sa.Column('codigo', sa.String(), nullable=False),
        sa.Column('descricao', sa.String(), nullable=False, server_default=''),
        sa.Column('ordem', sa.Integer(), nullable=False, server_default='0'),
        sa.UniqueConstraint('diagrama_id', 'codigo', name='uq_sdai_zona_alarme_codigo'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('sdai_zonas_alarme')

    with op.batch_alter_table('sdai_areas', schema=None) as batch_op:
        batch_op.drop_column('zona_alarme')
        batch_op.drop_column('zona_deteccao')
        batch_op.drop_column('maior_dimensao_m')
        batch_op.drop_column('area_m2')
        batch_op.drop_column('pavimento')
