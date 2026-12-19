"""endereco/tag automaticos - circuitos SDAI

Revision ID: 9b1c6f84e2d7
Revises: 7a3f9c21e5b4
Create Date: 2026-12-17 00:00:00.000000

"""
import uuid
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9b1c6f84e2d7'
down_revision: Union[str, Sequence[str], None] = '7a3f9c21e5b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('sdai_diagramas', schema=None) as batch_op:
        batch_op.add_column(sa.Column('tag_painel', sa.String(), nullable=False, server_default='CAI-01'))

    with op.batch_alter_table('sdai_lacos_config', schema=None) as batch_op:
        # override por laço (futuro: múltiplas centrais) - None = usa o tag_painel do diagrama.
        batch_op.add_column(sa.Column('tag_painel', sa.String(), nullable=True))

    with op.batch_alter_table('sdai_slc_dispositivos', schema=None) as batch_op:
        batch_op.add_column(sa.Column('id_interno', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('endereco_fixado', sa.Boolean(), nullable=False, server_default=sa.false()))

    # identidade estável de cada dispositivo (NAC de módulo e causa-efeito passam a referenciar este id, não a
    # tag, que muda quando o endereço automático é recalculado) - uma linha por linha já existente, nunca um
    # valor repetido fixo, senão a UNIQUE criada logo abaixo falharia com mais de um dispositivo já cadastrado.
    bind = op.get_bind()
    dispositivos = sa.table('sdai_slc_dispositivos', sa.column('id', sa.Integer), sa.column('id_interno', sa.String))
    for (id_,) in bind.execute(sa.select(dispositivos.c.id)).fetchall():
        bind.execute(dispositivos.update().where(dispositivos.c.id == id_).values(id_interno=str(uuid.uuid4())))

    with op.batch_alter_table('sdai_slc_dispositivos', schema=None) as batch_op:
        batch_op.alter_column('id_interno', nullable=False)
        batch_op.create_unique_constraint('uq_sdai_slc_dispositivo_id_interno', ['id_interno'])

    with op.batch_alter_table('sdai_circuitos_nac', schema=None) as batch_op:
        batch_op.add_column(sa.Column('origem_dispositivo_id', sa.String(), nullable=True))
        batch_op.create_foreign_key('fk_sdai_circuito_origem_dispositivo', 'sdai_slc_dispositivos',
                                     ['origem_dispositivo_id'], ['id_interno'])


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('sdai_circuitos_nac', schema=None) as batch_op:
        batch_op.drop_constraint('fk_sdai_circuito_origem_dispositivo', type_='foreignkey')
        batch_op.drop_column('origem_dispositivo_id')

    with op.batch_alter_table('sdai_slc_dispositivos', schema=None) as batch_op:
        batch_op.drop_constraint('uq_sdai_slc_dispositivo_id_interno', type_='unique')
        batch_op.drop_column('id_interno')
        batch_op.drop_column('endereco_fixado')

    with op.batch_alter_table('sdai_lacos_config', schema=None) as batch_op:
        batch_op.drop_column('tag_painel')

    with op.batch_alter_table('sdai_diagramas', schema=None) as batch_op:
        batch_op.drop_column('tag_painel')
