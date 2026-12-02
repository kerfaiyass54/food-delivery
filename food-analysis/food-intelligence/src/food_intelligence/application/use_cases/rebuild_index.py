from datetime import datetime, timezone

from food_intelligence.domain.ports import ProductAnalyticsRepository, SearchAnalyticsRepository


class RebuildProductIndex:
    def __init__(
        self,
        source: ProductAnalyticsRepository,
        destination: SearchAnalyticsRepository,
    ):
        self._source = source
        self._destination = destination

    def execute(self) -> dict:
        records = self._source.list_product_analytics()
        documents = []
        now = datetime.now(timezone.utc)
        for record in records:
            cooked_at = record.cooked_at
            if cooked_at.tzinfo is None:
                cooked_at = cooked_at.replace(tzinfo=timezone.utc)
            documents.append(
                {
                    "product_id": record.product_id,
                    "product_name": record.product_name,
                    "product_type": record.product_type,
                    "stock": record.stock,
                    "price": float(record.price) if record.price is not None else None,
                    "cooked_at": cooked_at.isoformat(),
                    "chef_id": record.chef_id,
                    "chef_name": record.chef_name,
                    "chef_speciality": record.chef_speciality,
                    "restaurant_id": record.restaurant_id,
                    "restaurant_name": record.restaurant_name,
                    "purchase_units": record.purchase_units,
                    "order_units": record.order_units,
                    "purchase_revenue": float(record.purchase_revenue),
                    "order_revenue": float(record.order_revenue),
                    "total_units": record.total_units,
                    "total_revenue": float(record.total_revenue),
                    "distinct_buyers": record.distinct_buyers,
                    "last_purchase_at": (
                        record.last_purchase_at.isoformat() if record.last_purchase_at else None
                    ),
                    "freshness_age_hours": max(
                        0.0, (now - cooked_at).total_seconds() / 3600
                    ),
                    "indexed_at": now.isoformat(),
                }
            )
        return {"indexed": self._destination.rebuild(documents), "completed_at": now}
