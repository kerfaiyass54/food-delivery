from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


ASSIGNED_DELIVERIES_SQL = text("""
    SELECT
        d."Id" AS delivery_id,
        d."FoodOrderId" AS order_id,
        d."Status" AS delivery_status,
        d."Date" AS delivery_date,
        o."Status" AS order_status,
        o."Time"::text AS order_time,
        o."TotalPrice" AS order_total
    FROM "Deliveries" d
    INNER JOIN "Orders" o ON o."Id" = d."FoodOrderId"
    WHERE d."DeliveryManId" = :delivery_man_id
    ORDER BY d."Date" DESC
    LIMIT 250
""")

DELIVERY_EXISTS_SQL = text("""
    SELECT d."Id" AS delivery_id, d."Status" AS delivery_status, o."Status" AS order_status
    FROM "Deliveries" d
    INNER JOIN "Orders" o ON o."Id" = d."FoodOrderId"
    WHERE d."Id" = :delivery_id AND d."DeliveryManId" = :delivery_man_id
""")


class CommandContextRepository:
    async def get_assignments(self, session: AsyncSession, delivery_man_id: int) -> list[dict]:
        result = await session.execute(ASSIGNED_DELIVERIES_SQL, {"delivery_man_id": delivery_man_id})
        return [dict(row) for row in result.mappings().all()]

    async def get_assigned_delivery(
        self, session: AsyncSession, delivery_man_id: int, delivery_id: int
    ) -> dict | None:
        result = await session.execute(
            DELIVERY_EXISTS_SQL,
            {"delivery_man_id": delivery_man_id, "delivery_id": delivery_id},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def delivery_man_exists(self, session: AsyncSession, delivery_man_id: int) -> bool:
        result = await session.execute(
            text('SELECT 1 FROM "DeliveryMen" WHERE "Id" = :delivery_man_id'),
            {"delivery_man_id": delivery_man_id},
        )
        return result.scalar_one_or_none() is not None
