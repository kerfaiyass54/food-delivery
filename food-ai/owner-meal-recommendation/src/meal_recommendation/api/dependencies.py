from fastapi import Request
from ..application.generate_recommendation import GenerateRecommendation
from ..domain.repositories import RecommendationRepository

def get_generate_recommendation(request: Request) -> GenerateRecommendation:
    return request.app.state.generate_recommendation

def get_recommendation_repository(request: Request) -> RecommendationRepository:
    return request.app.state.recommendation_repository
