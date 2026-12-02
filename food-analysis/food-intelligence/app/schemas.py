from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ProductDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: int
    product_name: str
    product_type: str
    stock: int = Field(ge=0)
    price: Decimal | None = None
    cooked_at: datetime
    chef_id: int
    chef_name: str
    chef_speciality: str
    restaurant_id: int | None = None
    restaurant_name: str | None = None
    purchase_units: int = 0
    order_units: int = 0
    purchase_revenue: Decimal = Decimal("0")
    order_revenue: Decimal = Decimal("0")
    total_units: int = 0
    total_revenue: Decimal = Decimal("0")
    distinct_buyers: int = 0
    last_purchase_at: datetime | None = None
    freshness_age_hours: float
    indexed_at: datetime


class ReindexResponse(BaseModel):
    indexed: int
    index: str
    completed_at: datetime


class AnalyticsOverview(BaseModel):
    products: int
    in_stock_products: int
    out_of_stock_products: int
    total_units_sold: int
    total_revenue: float
