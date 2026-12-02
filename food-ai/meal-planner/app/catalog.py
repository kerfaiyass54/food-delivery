from datetime import date, time, timedelta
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
           SELECT array_agg(d."Name"::text)
           FROM "RestaurantOperatingDays" rod
           JOIN "Days" d ON d."Id" = rod."DayId"
           WHERE rod."RestaurantId" = r."Id"
       ), ARRAY[]::text[]) AS operating_days,
       COALESCE((
           SELECT array_agg(d."Name"::text)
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


def load_menu() -> list[dict[str, Any]]:
    with psycopg.connect(
        get_settings().database_url,
        row_factory=dict_row,
        connect_timeout=5,
    ) as conn:
        return list(conn.execute(MENU_SQL).fetchall())


def is_restaurant_open(
    item: dict[str, Any],
    target_date: date,
    requested_time: time | None,
) -> bool:
    if item.get("restaurant_status") is None or int(item["restaurant_status"]) != 2:
        return False

    opens = item.get("time_open")
    closes = item.get("time_close")
    schedule_date = target_date
    if requested_time is not None and opens is not None and closes is not None:
        # For an overnight opening window, the after-midnight portion belongs
        # to the weekday on which the restaurant opened.
        if opens > closes and requested_time <= closes:
            schedule_date = target_date - timedelta(days=1)

    weekday = schedule_date.strftime("%A")
    operating_days = item.get("operating_days") or []
    off_days = item.get("off_days") or []
    if weekday not in operating_days or weekday in off_days:
        return False

    if requested_time is not None:
        if opens is None or closes is None:
            return False
        if opens <= closes:
            return opens <= requested_time <= closes
        return requested_time >= opens or requested_time <= closes
    return True
