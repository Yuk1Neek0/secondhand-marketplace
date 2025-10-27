# migrations/env.py
from logging.config import fileConfig
import os
import sys

from alembic import context
from sqlalchemy import pool, create_engine

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())  # load server/.env

# Alembic config
config = context.config

# Fail fast if DATABASE_URL missing
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL not set. Add it to server/.env, e.g. "
        "DATABASE_URL=postgresql+psycopg2://app:app@localhost:5432/appdb"
    )

# Make URL available to offline mode, too
config.set_main_option("sqlalchemy.url", DATABASE_URL)

# Logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Ensure app modules importable (server/.. is one level up)
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

# Import metadata
from extensions import db  # noqa: E402
from models import user, listing, negotiation, question, answer, event  # noqa: F401,E402

target_metadata = db.metadata


def include_object(object, name, type_, reflected, compare_to):
    """Include everything (tweak if needed)."""
    return True


def run_migrations_offline():
    """Offline mode: configure with URL only (no Engine)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Online mode: build Engine directly from DATABASE_URL."""
    connectable = create_engine(DATABASE_URL, poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=include_object,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
