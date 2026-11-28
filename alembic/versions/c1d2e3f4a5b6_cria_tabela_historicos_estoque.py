"""cria_tabela_historicos_estoque

Revision ID: c1d2e3f4a5b6
Revises: a1b2c3d4e5f6
Create Date: 2026-11-21 02:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c1d2e3f4a5b6'
down_revision: Union[str, Sequence[str], None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'historicos_estoque',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('produto_id', sa.Integer(), nullable=False),
        sa.Column('tipo', sa.Enum('entrada', 'saida', 'ajuste', 'devolucao', name='tipomovimentoenum'), nullable=False),
        sa.Column('quantidade', sa.Integer(), nullable=False),
        sa.Column('estoque_anterior', sa.Integer(), nullable=False),
        sa.Column('estoque_atual', sa.Integer(), nullable=False),
        sa.Column('custo_unitario', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('documento_referencia', sa.String(length=100), nullable=True),
        sa.Column('observacao', sa.String(length=500), nullable=True),
        sa.Column('criado_em', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['produto_id'], ['produtos.id'], name=op.f('fk_historicos_estoque_produto_id_produtos')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_historicos_estoque'))
    )


def downgrade() -> None:
    op.drop_table('historicos_estoque')
