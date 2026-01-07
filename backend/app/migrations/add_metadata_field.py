"""
Migration to add metadata field to extracted_claims table
"""
from alembic import op
import sqlalchemy as sa

def upgrade():
    # Add metadata JSON field to extracted_claims
    op.add_column('extracted_claims', 
                 sa.Column('claim_metadata', sa.JSON, nullable=True))

def downgrade():
    op.drop_column('extracted_claims', 'claim_metadata')