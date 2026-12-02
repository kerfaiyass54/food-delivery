from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.config import get_settings


CATALOG_SQL = """
WITH purchase_stats AS (
    SELECT "ProductId" AS product_id,
           SUM("Quantity")::bigint AS purchased_units,
           COUNT(DISTINCT "ClientId")::bigint AS buyers
    FROM "Purchases"
    GROUP BY "ProductId"
),
order_stats AS (
    SELECT op."ProductId" AS product_id,
           SUM(op."Quantity")::bigint AS ordered_units
    FROM "OrderProducts" op
    JOIN "Orders" o ON o."Id" = op."OrderId"
    WHERE o."Status" <> 'Cancelled'
    GROUP BY op."ProductId"
)
SELECT p."Id" AS product_id,
       p."Name" AS product_name,
       p."Type" AS product_type,
       p."Price" AS price,
       p."Stock" AS stock,
       c."Id" AS chef_id,
       c."Name" AS chef_name,
       c."Speciality" AS chef_speciality,
       COALESCE(ps.purchased_units, 0)::bigint AS purchased_units,
       COALESCE(os.ordered_units, 0)::bigint AS ordered_units,
       COALESCE(ps.buyers, 0)::bigint AS buyers
FROM "Products" p
JOIN "Chefs" c ON c."Id" = p."ChefId"
LEFT JOIN purchase_stats ps ON ps.product_id = p."Id"
LEFT JOIN order_stats os ON os.product_id = p."Id"
ORDER BY p."Id"
"""

CHEF_SQL = """
SELECT "Id" AS chef_id, "Name" AS chef_name, "Speciality" AS chef_speciality
FROM "Chefs"
WHERE "Id" = %s
"""


def load_catalog() -> list[dict[str, Any]]:
    with psycopg.connect(get_settings().database_url, row_factory=dict_row, connect_timeout=5) as conn:
        return list(conn.execute(CATALOG_SQL).fetchall())


def load_chef(chef_id: int) -> dict[str, Any] | None:
    with psycopg.connect(get_settings().database_url, row_factory=dict_row, connect_timeout=5) as conn:
        return conn.execute(CHEF_SQL, (chef_id,)).fetchone()
