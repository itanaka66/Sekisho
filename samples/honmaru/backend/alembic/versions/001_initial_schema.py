"""Initial schema: authors, posts, post_meta, terms, post_terms, media.

Revision ID: 001
Revises:
Create Date: 2026-12-10
"""

import sqlalchemy as sa

from alembic import op

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "authors",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("login", sa.String(255), nullable=False, unique=True),
        sa.Column("display_name", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), nullable=True),
    )

    op.create_table(
        "posts",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("slug", sa.String(255), nullable=False, unique=True),
        sa.Column("title", sa.String(1000), nullable=False),
        sa.Column("body_html", sa.Text(), nullable=False, server_default=""),
        sa.Column("author_id", sa.Integer(), sa.ForeignKey("authors.id"), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="publish"),
        sa.Column("wp_post_id", sa.Integer(), nullable=True, unique=True),
    )
    op.create_index("ix_posts_slug", "posts", ["slug"])
    op.create_index("ix_posts_status", "posts", ["status"])

    op.create_table(
        "post_meta",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "post_id", sa.Uuid(), sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("key", sa.String(255), nullable=False),
        sa.Column("value", sa.Text(), nullable=True),
    )

    op.create_table(
        "terms",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(255), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("taxonomy", sa.String(50), nullable=False),
        sa.UniqueConstraint("slug", "taxonomy", name="uq_terms_slug_taxonomy"),
    )

    op.create_table(
        "post_terms",
        sa.Column(
            "post_id", sa.Uuid(), sa.ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("term_id", sa.Integer(), sa.ForeignKey("terms.id"), primary_key=True),
    )

    op.create_table(
        "media",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("post_id", sa.Uuid(), sa.ForeignKey("posts.id"), nullable=True),
        sa.Column("url", sa.String(2048), nullable=False),
        sa.Column("alt_text", sa.String(1000), nullable=True),
        sa.Column("mime_type", sa.String(100), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("media")
    op.drop_table("post_terms")
    op.drop_table("terms")
    op.drop_table("post_meta")
    op.drop_index("ix_posts_status", "posts")
    op.drop_index("ix_posts_slug", "posts")
    op.drop_table("posts")
    op.drop_table("authors")
