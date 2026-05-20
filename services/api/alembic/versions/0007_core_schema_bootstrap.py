"""Core schema bootstrap (create_all with checkfirst)

This revision creates the core Wiqayah tables that were previously
created implicitly on app startup. For production, we run Alembic
migrations at container start and keep app startup free of DDL.

"""

from alembic import op

revision = "0007_core_schema_bootstrap"
down_revision = "0006_governance_v10_audit_exports"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()

    # Import SQLModel metadata and register all models
    from sqlmodel import SQLModel  # noqa
    import app.models  # noqa
    import app.models_ich_v9  # noqa
    import app.models_governance_v10  # noqa

    SQLModel.metadata.create_all(bind=bind, checkfirst=True)


def downgrade():
    bind = op.get_bind()

    from sqlmodel import SQLModel  # noqa
    import app.models  # noqa
    import app.models_ich_v9  # noqa
    import app.models_governance_v10  # noqa

    SQLModel.metadata.drop_all(bind=bind, checkfirst=True)
