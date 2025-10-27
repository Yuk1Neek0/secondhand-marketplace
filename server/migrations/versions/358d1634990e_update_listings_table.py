"""update listings table

Revision ID: 358d1634990e
Revises: 53f4b1bf60c7
Create Date: 2025-10-13 13:54:05.249569
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "358d1634990e"
down_revision = "53f4b1bf60c7"
branch_labels = None
depends_on = None


def upgrade():
    # --- 1) 新增列：先允许 NULL / 给临时默认，避免 NotNullViolation ---
    with op.batch_alter_table("listings") as batch_op:
        # 新增可空列
        batch_op.add_column(sa.Column("description", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("price_cents", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "is_active",
                sa.Boolean(),
                nullable=True,
                server_default=sa.text("true"),  # 临时默认
            )
        )
        # 和 created_at 一致，用带时区的时间；保持可空
        batch_op.add_column(sa.Column("deactivated_at", sa.DateTime(timezone=True), nullable=True))

    # --- 2) 回填旧数据（已有行） ---
    # price_cents 旧数据置 0
    op.execute("UPDATE listings SET price_cents = 0 WHERE price_cents IS NULL")
    # is_active 旧数据置 true（有默认也再兜一层）
    op.execute("UPDATE listings SET is_active = TRUE WHERE is_active IS NULL")
    # title 非空要求之前，先把 NULL 置为空串；并截断超长标题到 120
    op.execute("UPDATE listings SET title = '' WHERE title IS NULL")
    # 注意：LENGTH 在 PG 下是字符长度；LEFT 截断到 120
    op.execute("UPDATE listings SET title = LEFT(title, 120) WHERE LENGTH(title) > 120")

    # --- 3) 约束/类型调整（在 batch 中做） ---
    with op.batch_alter_table("listings") as batch_op:
        # 把 price_cents 改成 NOT NULL
        batch_op.alter_column("price_cents", existing_type=sa.Integer(), nullable=False)
        # 把 is_active 改成 NOT NULL 并移除临时默认
        batch_op.alter_column(
            "is_active",
            existing_type=sa.Boolean(),
            nullable=False,
            server_default=None,
        )
        # 把 title 设为 NOT NULL 且长度 120
        batch_op.alter_column(
            "title",
            existing_type=sa.String(length=200),
            type_=sa.String(length=120),
            nullable=False,
        )

    # --- 4) 删除模型中已去掉的约束/字段 ---
    # 索引名来自你之前的结构（autogenerate 给出的名字）
    op.drop_index(op.f("ix_listings_seller_id"), table_name="listings")
    # 唯一约束（如果存在则删除；有的 PG 版本要求此名严格一致）
    op.drop_constraint(op.f("listings_sold_to_nego_id_key"), "listings", type_="unique")
    # 删除不再需要的列
    with op.batch_alter_table("listings") as batch_op:
        batch_op.drop_column("status")
        batch_op.drop_column("sold_to_nego_id")

    # --- 5) 注意：我们不去修改 created_at ---
    # 保留原来的 timestamptz NOT NULL，不做 unsafe 的类型/可空变更。


def downgrade():
    # 逆向恢复被删除的列/索引/约束；为安全起见，先以可空方式加回列再回填，再设为与旧约束一致。

    # 1) 加回被删除的列（先可空）
    with op.batch_alter_table("listings") as batch_op:
        batch_op.add_column(sa.Column("sold_to_nego_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("status", sa.String(length=32), nullable=True))

    # 2) 回填（给 status 一个默认值），然后把 status 设回 NOT NULL
    op.execute("UPDATE listings SET status = COALESCE(status, 'active')")
    with op.batch_alter_table("listings") as batch_op:
        batch_op.alter_column("status", existing_type=sa.String(length=32), nullable=False)

    # 3) 恢复索引/唯一约束
    op.create_index(op.f("ix_listings_seller_id"), "listings", ["seller_id"], unique=False)
    op.create_unique_constraint(op.f("listings_sold_to_nego_id_key"), "listings", ["sold_to_nego_id"])

    # 4) 把 title 改回旧定义（可空 + 长度 200）
    with op.batch_alter_table("listings") as batch_op:
        batch_op.alter_column(
            "title",
            existing_type=sa.String(length=120),
            type_=sa.String(length=200),
            nullable=True,
        )

    # 5) 删除此次新增列
    with op.batch_alter_table("listings") as batch_op:
        batch_op.drop_column("deactivated_at")
        batch_op.drop_column("is_active")
        batch_op.drop_column("price_cents")
        batch_op.drop_column("description")

    # 6) 我们在 upgrade 中没有改 created_at，这里也不改回
