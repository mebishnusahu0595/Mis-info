from logging.config import fileConfig
import os
import sys
from sqlalchemy import create_engine
from alembic import context

# add project path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.db.session import Base
from app.core.config import settings

config = context.config

fileConfig(config.config_file_name)

target_metadata = Base.metadata

def run_migrations_online():
    connectable = create_engine(os.environ.get("SQLALCHEMY_DATABASE_URL", settings.SQLALCHEMY_DATABASE_URL))
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    raise RuntimeError("Offline mode not supported in this env.py")
else:
    run_migrations_online()
