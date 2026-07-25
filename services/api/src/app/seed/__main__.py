from pathlib import Path

from alembic import command
from alembic.config import Config

from app.config import get_settings
from app.database import create_database_engine, create_session_factory
from app.seed import seed_database


def main() -> None:
    settings = get_settings()
    api_root = Path(__file__).resolve().parents[3]
    config = Config(str(api_root / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", settings.database_url)
    command.upgrade(config, "head")
    engine = create_database_engine(settings)
    try:
        seed_database(create_session_factory(engine))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
