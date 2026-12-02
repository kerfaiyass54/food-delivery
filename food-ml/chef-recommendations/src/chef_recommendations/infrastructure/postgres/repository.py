import psycopg
from psycopg.rows import dict_row

from chef_recommendations.config import get_settings
from chef_recommendations.domain.models import ChefProfile, ProductCandidate


CATALOG_SQL = """
WITH purchase_stats AS (
    SELECT "ProductId" AS product_id,
           SUM("Quantity")::bigint AS purchased_units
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
SELECT p."Id" AS product_id, p."Name" AS product_name, p."Type" AS product_type,
       p."Price" AS price, p."Stock" AS stock,
       c."Id" AS chef_id, c."Name" AS chef_name, c."Speciality" AS chef_speciality,
       COALESCE(ps.purchased_units, 0) AS purchased_units,
       COALESCE(os.ordered_units, 0) AS ordered_units
FROM "Products" p
JOIN "Chefs" c ON c."Id" = p."ChefId"
LEFT JOIN purchase_stats ps ON ps.product_id = p."Id"
LEFT JOIN order_stats os ON os.product_id = p."Id"
ORDER BY p."Id"
"""

CHEF_SQL = """
SELECT "Id" AS chef_id, "Name" AS name, "Speciality" AS speciality
FROM "Chefs" WHERE "Id" = %s
"""


class PostgresCatalogueRepository:
    def list_recommendation_candidates(self) -> list[ProductCandidate]:
        settings = get_settings()
        with psycopg.connect(settings.database_url, row_factory=dict_row, connect_timeout=5) as conn:
            rows = conn.execute(CATALOG_SQL).fetchall()
        return [ProductCandidate(**row) for row in rows]

    def get_chef(self, chef_id: int) -> ChefProfile | None:
        settings = get_settings()
        with psycopg.connect(settings.database_url, row_factory=dict_row, connect_timeout=5) as conn:
            row = conn.execute(CHEF_SQL, (chef_id,)).fetchone()
        return ChefProfile(**row) if row else None
