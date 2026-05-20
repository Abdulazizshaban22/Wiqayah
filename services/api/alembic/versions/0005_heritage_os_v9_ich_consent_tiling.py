"""Heritage OS v9: ICH + Consent + Twin Tiling"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0005_heritage_os_v9_ich_consent_tiling"
# NOTE: if you already have a 0004/0006 in your branch, set this manually.
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "ich_inventory_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("ich_element_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("inventory_method", sa.Text(), nullable=False),
        sa.Column("community_participation", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("risks", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("safeguarding_needs", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_ich_inventory_records_tenant_id", "ich_inventory_records", ["tenant_id"])
    op.create_index("ix_ich_inventory_records_ich_element_id", "ich_inventory_records", ["ich_element_id"])
    op.create_index("ix_ich_inventory_records_workspace_id", "ich_inventory_records", ["workspace_id"])

    op.create_table(
        "ich_community_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("community_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("ich_element_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("held_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("location", sa.Text(), nullable=True),
        sa.Column("minutes_evidence_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("attendance", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("outcomes", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_ich_community_sessions_tenant_id", "ich_community_sessions", ["tenant_id"])

    op.create_table(
        "ich_consent_matrix",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("subject_type", sa.Text(), nullable=False),
        sa.Column("subject_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("allowed_uses", postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
        sa.Column("restricted_uses", postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("evidence_item_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_ich_consent_matrix_tenant_id", "ich_consent_matrix", ["tenant_id"])

    op.create_table(
        "ich_transcripts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("ich_element_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("evidence_item_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("language", sa.Text(), nullable=True),
        sa.Column("dialect_hint", sa.Text(), nullable=True),
        sa.Column("transcript_text", sa.Text(), nullable=True),
        sa.Column("tokens_meta", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_ich_transcripts_tenant_id", "ich_transcripts", ["tenant_id"])

    op.create_table(
        "ich_knowledge_units",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("ich_element_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("unit_type", sa.Text(), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Numeric(5, 2), nullable=True),
        sa.Column("source_evidence_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_ich_knowledge_units_tenant_id", "ich_knowledge_units", ["tenant_id"])

    op.create_table(
        "twin_tiling_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source_model_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("tiler", sa.Text(), nullable=False),
        sa.Column("output_tileset_model_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("metrics", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_twin_tiling_jobs_tenant_id", "twin_tiling_jobs", ["tenant_id"])

    op.create_table(
        "twin_tileset_metadata",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("model_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tileset_json_evidence_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("bounding_volume", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("geometric_error", sa.Numeric(18, 6), nullable=True),
        sa.Column("content_types", postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_twin_tileset_metadata_tenant_id", "twin_tileset_metadata", ["tenant_id"])

def downgrade():
    op.drop_table("twin_tileset_metadata")
    op.drop_table("twin_tiling_jobs")
    op.drop_table("ich_knowledge_units")
    op.drop_table("ich_transcripts")
    op.drop_table("ich_consent_matrix")
    op.drop_table("ich_community_sessions")
    op.drop_table("ich_inventory_records")
