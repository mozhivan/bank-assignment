"""Initial schema of the `core_banking` database (plan §6), and the app role's grants.

Revision ID: 0001
Revises: (none)
Create Date: 2026-12-09
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from migrations._grants import grant_to_app

revision: str = '0001'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('accounts',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('customer_id', sa.UUID(), nullable=False),
    sa.Column('iban_masked', sa.String(length=34), nullable=False),
    sa.Column('currency', sa.String(length=3), nullable=False),
    sa.Column('kind', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_accounts_customer_id'), 'accounts', ['customer_id'], unique=False)
    op.create_table('facilities',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('customer_id', sa.UUID(), nullable=False),
    sa.Column('kind', sa.String(length=64), nullable=False),
    sa.Column('limit_aed', sa.Numeric(precision=18, scale=2), nullable=False),
    sa.Column('utilised_aed', sa.Numeric(precision=18, scale=2), nullable=False),
    sa.Column('expires_on', sa.Date(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_facilities_customer_id'), 'facilities', ['customer_id'], unique=False)
    op.create_table('kyc_reviews',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('customer_id', sa.UUID(), nullable=False),
    sa.Column('last_reviewed_on', sa.Date(), nullable=False),
    sa.Column('next_due_on', sa.Date(), nullable=False),
    sa.Column('risk_rating', sa.String(length=16), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_kyc_reviews_customer_id'), 'kyc_reviews', ['customer_id'], unique=False)
    op.create_table('transactions',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('account_id', sa.UUID(), nullable=False),
    sa.Column('booked_on', sa.Date(), nullable=False),
    sa.Column('amount_aed', sa.Numeric(precision=18, scale=2), nullable=False),
    sa.Column('direction', sa.String(length=6), nullable=False),
    sa.Column('counterparty', sa.String(length=200), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("direction IN ('credit', 'debit')", name='direction_valid'),
    sa.ForeignKeyConstraint(['account_id'], ['accounts.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_transactions_account_booked', 'transactions', ['account_id', 'booked_on'], unique=False)

    # Read-only for the backend: only the seed jobs (job_admin) write here.
    grant_to_app("SELECT", "accounts", "transactions", "facilities", "kyc_reviews")


def downgrade() -> None:
    op.drop_index('ix_transactions_account_booked', table_name='transactions')
    op.drop_table('transactions')
    op.drop_index(op.f('ix_kyc_reviews_customer_id'), table_name='kyc_reviews')
    op.drop_table('kyc_reviews')
    op.drop_index(op.f('ix_facilities_customer_id'), table_name='facilities')
    op.drop_table('facilities')
    op.drop_index(op.f('ix_accounts_customer_id'), table_name='accounts')
    op.drop_table('accounts')
