import asyncpg
from event_recommendation.domain.models import EventCandidate

class PostgresCandidateRepository:
    def __init__(self, pool: asyncpg.Pool):
        self._pool = pool

    async def find_for_client(self, client_id: int, budget: float, city: str) -> list[EventCandidate]:
        # Address is the available location field in the current Restaurant entity.
        query = """
            SELECT e."Id" AS event_id, e."Name" AS event_name,
                   e."Date"::text AS event_date, e."Hour"::text AS event_hour,
                   e."Theme" AS theme, e."Description" AS description,
                   e."TicketPrice" AS ticket_price,
                   r."Id" AS restaurant_id, r."Name" AS restaurant_name,
                   r."Address" AS restaurant_address,
                   COUNT(t."Id")::int AS popularity
            FROM "Events" e
            JOIN "Restaurants" r ON r."Id" = e."RestaurantId"
            LEFT JOIN "Tickets" t ON t."EventId" = e."Id"
            WHERE e."Status" IN ('Scheduled', 'Delayed')
              AND (e."Date" > CURRENT_DATE OR
                   (e."Date" = CURRENT_DATE AND e."Hour" >= LOCALTIME))
              AND e."TicketPrice" <= $2
              AND r."Address" ILIKE '%' || $3 || '%'
              AND NOT EXISTS (
                  SELECT 1 FROM "Tickets" mine
                  WHERE mine."EventId" = e."Id" AND mine."ClientId" = $1
              )
            GROUP BY e."Id", r."Id"
            ORDER BY e."Date", e."Hour"
        """
        async with self._pool.acquire() as connection:
            rows = await connection.fetch(query, client_id, budget, city)
        return [
            EventCandidate(
                event_id=row["event_id"], event_name=row["event_name"],
                event_date=row["event_date"], event_hour=row["event_hour"],
                theme=row["theme"], description=row["description"],
                ticket_price=float(row["ticket_price"]), restaurant_id=row["restaurant_id"],
                restaurant_name=row["restaurant_name"], restaurant_address=row["restaurant_address"],
                popularity=row["popularity"]
            ) for row in rows
        ]
