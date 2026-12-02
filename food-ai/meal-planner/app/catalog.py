from datetime import date, time
from decimal import Decimal
from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.config import get_settings


MENU_SQL = """
SELECT p."Id" AS product_id,
       p."Name" AS product_name,
       p."Type" AS product_type,
       p."Price" AS price,
       p."Stock" AS stock,
       c."Id" AS chef_id,
       c."Name" AS chef_name,
       c."Speciality" AS chef_speciality,
       r."Id" AS restaurant_id,
       r."Name" AS restaurant_name,
       r."Status" AS restaurant_status,
       r."TimeOpen" AS time_open,
       r."TimeClose" AS time_close,
       COALESCE((
           SELECT array_agg(d."Name")
           FROM "RestaurantOperatingDays" rod
           JOIN "Days" d ON d."Id" = rod."DayId"
           WHERE rod."RestaurantId" = r."Id"
       ), ARRAY[]::text[]) AS operating_days,
       COALESCE((
           SELECT array_agg(d."Name")
           FROM "RestaurantOffDays" rd
           JOIN "Days" d ON d."Id" = rd."DayId"
           WHERE rd."RestaurantId" = r."Id"
       ), ARRAY[]::text[]) AS off_days
FROM "Products" p
JOIN "Chefs" c ON c."Id" = p."ChefId"
JOIN "Restaurants" r ON r."Id" = c."RestaurantId"
WHERE p."Stock" > 0 AND p."Price" IS NOT NULL AND p."Price" > 0
ORDER BY r."Id", p."Id"
"""

CLIENT_BUDGET_SQL = 'SELECT "Budget" FROM "Clients" WHERE "Id" = %s'


def load_menu() -> list[dict[str, Any]]:
    with psycopg.connect(get_settings().database_url, row_factory=dict_row, connect_timeout=5) as conn:
        return list(conn.execute(MENU_SQL).fetchall())


def load_client_budget(client_id: int) -> Decimal | None:
    with psycopg.connect(get_settings().database_url, row_factory=dict_row, connect_timeout=5) as conn:
        row = conn.execute(CLIENT_BUDGET_SQL, (client_id,)).fetchone()
        return row["Budget"] if row else None


def is_restaurant_open(item: dict[str, Any], target_date: date, requested_time: time | None) -> bool:
    if int(item["restaurant_status"]) != 2:
        return False
    weekday = target_date.strftime("%A")
    operating_days = item["operating_days"] or []
    off_days = item["off_days"] or []
    if weekday not in operating_days or weekday in off_days:
        return False
    if requested_time is not None:
        opens = item["time_open"]
        closes = item["time_close"]
        if opens is None or closes is None:
            return False
        if opens <= closes:
            if not opens <= requested_time <= closes:
                return False
        elif not (requested_time >= opens or requested_time <= closes):
            return False
    return True
