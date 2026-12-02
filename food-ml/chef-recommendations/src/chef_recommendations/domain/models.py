from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class ProductCandidate:
    product_id: int
    product_name: str
    product_type: str
    price: Decimal | None
    stock: int
    chef_id: int
    chef_name: str
    chef_speciality: str
    purchased_units: int = 0
    ordered_units: int = 0

    @property
    def observed_demand(self) -> int:
        return max(0, self.purchased_units) + max(0, self.ordered_units)


@dataclass(frozen=True, slots=True)
class ChefProfile:
    chef_id: int
    name: str
    speciality: str


@dataclass(frozen=True, slots=True)
class Recommendation:
    product_id: int
    product_name: str
    product_type: str
    price: Decimal | None
    reference_chef: str
    observed_demand: int
    available_stock: int
    score: float
    reasons: tuple[str, ...]
