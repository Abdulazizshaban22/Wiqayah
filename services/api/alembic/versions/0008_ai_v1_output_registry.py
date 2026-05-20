"""AI v1 Output Registry (AIInference)

Adds table to store auditable AI inference outputs: provenance + policy snapshots.
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0008_ai_v1_output_registry"
down_revision = "0007_core_schema_bootstrap"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "aiinference",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("object_type", sa.String(), nullable=False),
        sa.Column("object_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("purpose", sa.String(), nullable=False),
        sa.Column("model_family", sa.String(), nullable=False),
        sa.Column("model_version", sa.String(), nullable=False, server_default="v1"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0"),
        sa.Column("uncertainty", sa.Float(), nullable=False, server_default="0"),
        sa.Column("inputs_json", postgresql.JSONB(), nullable=True),
        sa.Column("outputs_json", postgresql.JSONB(), nullable=True),
        sa.Column("provenance_json", postgresql.JSONB(), nullable=True),
        sa.Column("policy_json", postgresql.JSONB(), nullable=True),
    )
    op.create_index("ix_aiinference_created_at", "aiinference", ["created_at"])
    op.create_index("ix_aiinference_tenant_id", "aiinference", ["tenant_id"])
    op.create_index("ix_aiinference_object_type", "aiinference", ["object_type"])
    op.create_index("ix_aiinference_object_id", "aiinference", ["object_id"])
    op.create_index("ix_aiinference_purpose", "aiinference", ["purpose"])
    op.create_index("ix_aiinference_model_family", "aiinference", ["model_family"])
    op.create_index("ix_aiinference_model_version", "aiinference", ["model_version"])


def downgrade():
    op.drop_index("ix_aiinference_model_version", table_name="aiinference")
    op.drop_index("ix_aiinference_model_family", table_name="aiinference")
    op.drop_index("ix_aiinference_purpose", table_name="aiinference")
    op.drop_index("ix_aiinference_object_id", table_name="aiinference")
    op.drop_index("ix_aiinference_object_type", table_name="aiinference")
    op.drop_index("ix_aiinference_tenant_id", table_name="aiinference")
    op.drop_index("ix_aiinference_created_at", table_name="aiinference")
    op.drop_table("aiinference")
