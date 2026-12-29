
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy import text
from sqlalchemy.engine import make_url

from src.core.config import settings

if not settings.DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from configuration")

database_url = make_url(settings.DATABASE_URL)

# Extract SSL requirement and remove URL-level SSL parameters.
ssl_required = (
    database_url.query.get("ssl") == "require"
    or database_url.query.get("sslmode") == "require"
)

clean_query = {
    key: value
    for key, value in database_url.query.items()
    if key not in ("ssl", "sslmode", "channel_binding")
}

database_url = database_url.set(query=clean_query)

engine = create_async_engine(
    database_url,
    connect_args={"ssl": "require"} if ssl_required else {},
    pool_pre_ping=True,
    echo=False,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


async def check_db_connection() -> bool:
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    return True
