import asyncio
from app.database import engine, Base
from app.models import *  # noqa: F401 — register all models


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()
    print("All tables created successfully.")


if __name__ == "__main__":
    asyncio.run(init_db())
