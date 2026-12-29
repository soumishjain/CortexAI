
from contextlib import asynccontextmanager

from psycopg_pool import AsyncConnectionPool
from sqlalchemy.engine import make_url

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from src.core.config import settings


@asynccontextmanager
async def checkpoint_lifespan():
    database_url = make_url(settings.DATABASE_URL)

    # Remove asyncpg-specific SSL parameter.
    clean_query = {
        key: value
        for key, value in database_url.query.items()
        if key not in ("ssl", "sslmode", "channel_binding")
    }

    # psycopg uses sslmode=require.
    clean_query["sslmode"] = "require"

    connection_string = database_url.set(
        drivername="postgresql",
        query=clean_query,
    ).render_as_string(hide_password=False)

    async with AsyncConnectionPool(
        conninfo=connection_string,
        min_size=1,
        max_size=5,
        open=False,
        kwargs={
            "autocommit": True,
            "prepare_threshold": 0,
        },
    ) as pool:

        checkpointer = AsyncPostgresSaver(pool)

        await checkpointer.setup()

        yield checkpointer
