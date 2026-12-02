import psycopg
from psycopg.rows import dict_row

from meal_planner.config import get_settings
from meal_planner.domain.models import MenuItem


MENU_SQL = """
SELECT p."Id" AS product_id, p."Name" AS product_name, p."Type" AS product_type,
       p."Price" AS price, p."Stock" AS stock,
       c."Id" AS chef_id, c."Name" AS chef_name, c."Speciality" AS chef_speciality,
       r."Id" AS restaurant_id, r."Name" AS restaurant_name,
       r."Status" AS restaurant_status, r."TimeOpen" AS time_open, r."TimeClose" AS time_close,
       COALESCE((
           SELECT array_agg(d."Name"::text) FROM "RestaurantOperatingDays" rod
           JOIN "Days" d ON d."Id" = rod."DayId" WHERE rod."RestaurantId" = r."Id"
       ), ARRAY[]::text[]) AS operating_days,
       COALESCE((
           SELECT array_agg(d."Name"::text) FROM "RestaurantOffDays" rd
           JOIN "Days" d ON d."Id" = rd."DayId" WHERE rd."RestaurantId" = r."Id"
       ), ARRAY[]::text[]) AS off_days
FROM "Products" p
JOIN "Chefs" c ON c."Id" = p."ChefId"
JOIN "Restaurants" r ON r."Id" = c."RestaurantId"
WHERE p."Stock" > 0 AND p."Price" IS NOT NULL AND p."Price" > 0
ORDER BY r."Id", p."Id"
"""


class PostgresMenuRepository:
    def list_available_menu(self) -> list[MenuItem]:
        settings = get_settings()
        with psycopg.connect(settings.database_url, row_factory=dict_row, connect_timeout=5) as conn:
            rows = conn.execute(MENU_SQL).fetchall()
        return [
            MenuItem(
                **{
                    **row,
                    "operating_days": tuple(row["operating_days"] or ()),
                    "off_days": tuple(row["off_days"] or ()),
                }
            )
            for row in rows
        ]
