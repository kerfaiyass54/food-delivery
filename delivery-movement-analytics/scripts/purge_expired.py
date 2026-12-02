import asyncio

from app.core.database import engine
from app.core.elasticsearch import close_elasticsearch, connect_elasticsearch
from app.services.retention_service import purge_expired_movement_data


async def main() -> None:
    await connect_elasticsearch()
    try:
        result = await purge_expired_movement_data()
        print("Expired movement data removed:", result)
    finally:
        await close_elasticsearch()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
