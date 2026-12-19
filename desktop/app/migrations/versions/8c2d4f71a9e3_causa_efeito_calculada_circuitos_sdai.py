"""causa e efeito calculada - circuitos SDAI

Revision ID: 8c2d4f71a9e3
Revises: 3f6a9d2c7b1e
Create Date: 2026-12-19 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8c2d4f71a9e3'
down_revision: Union[str, Sequence[str], None] = '3f6a9d2c7b1e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('sdai_slc_dispositivos', schema=None) as batch_op:
        batch_op.add_column(sa.Column('evento', sa.String(), nullable=False, server_default=''))

    with op.batch_alter_table('sdai_circuitos_nac', schema=None) as batch_op:
        batch_op.add_column(sa.Column('funcao', sa.String(), nullable=False, server_default=''))
        batch_op.add_column(sa.Column('zonas_alarme', sa.String(), nullable=False, server_default=''))

    op.create_table(
        'sdai_saidas_modulo',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('diagrama_id', sa.Integer(), sa.ForeignKey('sdai_diagramas.id'), nullable=False),
        sa.Column('dispositivo_id', sa.String(), sa.ForeignKey('sdai_slc_dispositivos.id_interno'), nullable=False),
        sa.Column('funcao', sa.String(), nullable=False, server_default=''),
        sa.Column('zonas_alarme', sa.String(), nullable=False, server_default=''),
        sa.Column('ordem', sa.Integer(), nullable=False, server_default='0'),
        sa.UniqueConstraint('diagrama_id', 'dispositivo_id', name='uq_sdai_saida_modulo_dispositivo'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('sdai_saidas_modulo')

    with op.batch_alter_table('sdai_circuitos_nac', schema=None) as batch_op:
        batch_op.drop_column('zonas_alarme')
        batch_op.drop_column('funcao')

    with op.batch_alter_table('sdai_slc_dispositivos', schema=None) as batch_op:
        batch_op.drop_column('evento')
