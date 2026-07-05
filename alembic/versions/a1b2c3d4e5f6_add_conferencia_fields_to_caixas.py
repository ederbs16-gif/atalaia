"""add_conferencia_fields_to_caixas

Revision ID: a1b2c3d4e5f6
Revises: 8786ef31a4df
Create Date: 2026-07-01

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = '8786ef31a4df'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('caixas', sa.Column('valor_dinheiro_conferido', sa.Numeric(10, 2), nullable=True))
    op.add_column('caixas', sa.Column('valor_cartao_conferido',   sa.Numeric(10, 2), nullable=True))
    op.add_column('caixas', sa.Column('valor_pix_conferido',      sa.Numeric(10, 2), nullable=True))
    op.add_column('caixas', sa.Column('total_conferido',          sa.Numeric(10, 2), nullable=True))
    op.add_column('caixas', sa.Column('total_sistema',            sa.Numeric(10, 2), nullable=True))
    op.add_column('caixas', sa.Column('diferenca',                sa.Numeric(10, 2), nullable=True))
    op.add_column('caixas', sa.Column('observacao_fechamento',    sa.Text(),         nullable=True))


def downgrade() -> None:
    op.drop_column('caixas', 'observacao_fechamento')
    op.drop_column('caixas', 'diferenca')
    op.drop_column('caixas', 'total_sistema')
    op.drop_column('caixas', 'total_conferido')
    op.drop_column('caixas', 'valor_pix_conferido')
    op.drop_column('caixas', 'valor_cartao_conferido')
    op.drop_column('caixas', 'valor_dinheiro_conferido')
