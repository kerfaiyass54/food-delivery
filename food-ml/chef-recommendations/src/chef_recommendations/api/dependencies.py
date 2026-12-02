from functools import lru_cache

from chef_recommendations.application.catalogue_cache import CatalogueCache
from chef_recommendations.application.recommend_products import RecommendProducts
from chef_recommendations.infrastructure.ml.product_model import ProductContentModel
from chef_recommendations.infrastructure.postgres.repository import PostgresCatalogueRepository


@lru_cache
def get_repository() -> PostgresCatalogueRepository:
    return PostgresCatalogueRepository()


@lru_cache
def get_catalogue_cache() -> CatalogueCache:
    return CatalogueCache(get_repository())


@lru_cache
def get_product_recommender() -> RecommendProducts:
    return RecommendProducts()


@lru_cache
def get_product_content_model() -> ProductContentModel:
    return ProductContentModel()
