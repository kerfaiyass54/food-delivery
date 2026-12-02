from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

class MongoDatabase:
    def __init__(self, connection_string: str, database_name: str) -> None:
        self._client = AsyncIOMotorClient(connection_string, serverSelectionTimeoutMS=5000, uuidRepresentation="standard")
        self.database: AsyncIOMotorDatabase = self._client[database_name]

    async def check_connection(self) -> None:
        await self._client.admin.command("ping")

    async def close(self) -> None:
        self._client.close()
