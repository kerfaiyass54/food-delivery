from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class ProductAnalytics:
    product_id: int
    product_name: str
    product_type: str
    stock: int
    price: Decimal | None
    cooked_at: datetime
    chef_id: int
    chef_name: str
    chef_speciality: str
    restaurant_id: int | None
    restaurant_name: str | None
    purchase_units: int
    order_units: int
    purchase_revenue: Decimal
    order_revenue: Decimal
    distinct_buyers: int
    last_purchase_at: datetime | None

    @property
    def total_units(self) -> int:
        return self.purchase_units + self.order_units

    @property
    def total_revenue(self) -> Decimal:
        return self.purchase_revenue + self.order_revenue


@dataclass(frozen=True, slots=True)
class AnalyticsOverview:
    products: int
    in_stock_products: int
    out_of_stock_products: int
    total_units_sold: int
    total_revenue: float
