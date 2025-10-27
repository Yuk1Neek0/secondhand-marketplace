from alembic import op
import sqlalchemy as sa

# Alembic revision identifiers
revision = "2a86b79a8718"        # 保持与你文件名开头一致
down_revision = "358d1634990e"   # 指向上一个文件名里的编号
branch_labels = None
depends_on = None


def upgrade():
    # PostgreSQL 下为 listings 表新增可空的 image_url 列，长度 2048
    op.add_column(
        "listings",
        sa.Column("image_url", sa.String(length=2048), nullable=True)
    )

    # 可选：如果你希望查询时按 image_url 过滤，可以建个索引（可跳过）
    # op.create_index("ix_listings_image_url", "listings", ["image_url"], unique=False)


def downgrade():
    # 可选：如果上面建了索引，这里要先删索引
    # op.drop_index("ix_listings_image_url", table_name="listings")

    op.drop_column("listings", "image_url")
