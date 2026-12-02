from datetime import datetime, timezone
from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.config import get_settings


PRODUCT_ANALYTICS_SQL = """
WITH purchase_stats AS (
    SELECT p."ProductId" AS product_id,
           SUM(p."Quantity")::bigint AS purchase_units,
           SUM(p."Price" * p."Quantity")::numeric AS purchase_revenue,
           COUNT(DISTINCT p."ClientId")::bigint AS distinct_buyers,
           MAX(p."Date") AS last_purchase_at
    FROM "Purchases" p
    GROUP BY p."ProductId"
),
order_stats AS (
    SELECT op."ProductId" AS product_id,
           SUM(op."Quantity")::bigint AS order_units,
           SUM(COALESCE(pr."Price", 0) * op."Quantity")::numeric AS order_revenue
    FROM "OrderProducts" op
    JOIN "Orders" o ON o."Id" = op."OrderId"
    JOIN "Products" pr ON pr."Id" = op."ProductId"
    WHERE o."Status" <> 'Cancelled'
    GROUP BY op."ProductId"
)
SELECT pr."Id" AS product_id,
       pr."Name" AS product_name,
       pr."Type" AS product_type,
       pr."Stock" AS stock,
       pr."Price" AS price,
       pr."CookDate" AS cooked_at,
       ch."Id" AS chef_id,
       ch."Name" AS chef_name,
       ch."Speciality" AS chef_speciality,
       ch."RestaurantId" AS restaurant_id,
       r."Name" AS restaurant_name,
       COALESCE(ps.purchase_units, 0)::bigint AS purchase_units,
       COALESCE(os.order_units, 0)::bigint AS order_units,
       COALESCE(ps.purchase_revenue, 0)::numeric AS purchase_revenue,
       COALESCE(os.order_revenue, 0)::numeric AS order_revenue,
       COALESCE(ps.distinct_buyers, 0)::bigint AS distinct_buyers,
       ps.last_purchase_at
FROM "Products" pr
JOIN "Chefs" ch ON ch."Id" = pr."ChefId"
LEFT JOIN "Restaurants" r ON r."Id" = ch."RestaurantId"
LEFT JOIN purchase_stats ps ON ps.product_id = pr."Id"
LEFT JOIN order_stats os ON os.product_id = pr."Id"
ORDER BY pr."Id"
"""


def fetch_product_documents() -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc)
    with psycopg.connect(get_settings().database_url, row_factory=dict_row, connect_timeout=5) as connection:
        rows = connection.execute(PRODUCT_ANALYTICS_SQL).fetchall()

    documents: list[dict[str, Any]] = []
    for row in rows:
        cooked_at = row["cooked_at"]
        if cooked_at.tzinfo is None:
            cooked_at = cooked_at.replace(tzinfo=timezone.utc)
        purchase_units = int(row["purchase_units"])
        order_units = int(row["order_units"])
        purchase_revenue = row["purchase_revenue"] or 0
        order_revenue = row["order_revenue"] or 0
        documents.append({
            **row,
            "price": str(row["price"]) if row["price"] is not None else None,
            "purchase_units": purchase_units,
            "order_units": order_units,
            "total_units": purchase_units + order_units,
            "purchase_revenue": float(purchase_revenue),
            "order_revenue": float(order_revenue),
            "total_revenue": float(purchase_revenue + order_revenue),
            "freshness_age_hours": max(0.0, (now - cooked_at).total_seconds() / 3600),
            "indexed_at": now.isoformat(),
            "cooked_at": cooked_at.isoformat(),
            "last_purchase_at": row["last_purchase_at"].isoformat() if row["last_purchase_at"] else None,
        })
    return documents
