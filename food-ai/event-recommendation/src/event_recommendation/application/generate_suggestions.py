from datetime import datetime, timezone
from event_recommendation.application.ranking_service import EventRankingService
from event_recommendation.application.request_validator import RequestValidator
from event_recommendation.infrastructure.postgres_candidate_repository import PostgresCandidateRepository
from event_recommendation.infrastructure.mongo_suggestion_repository import MongoSuggestionRepository

class GenerateSuggestions:
    def __init__(self, candidates: PostgresCandidateRepository, ranking: EventRankingService,
                 persistence: MongoSuggestionRepository, limit: int):
        self._candidates = candidates
        self._ranking = ranking
        self._persistence = persistence
        self._limit = limit
        self._validator = RequestValidator()

    async def execute(self, message: dict) -> dict:
        request = self._validator.parse(message)
        candidates = await self._candidates.find_for_client(request.client_id, request.budget, request.city)
        suggestions = self._ranking.rank(candidates, request.budget, self._limit)
        response = {
            "messageId": request.message_id,
            "correlationId": request.correlation_id,
            "messageType": "EventRecommendationsGenerated",
            "version": 1,
            "clientId": request.client_id,
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "modelVersion": self._ranking.model_version,
            "suggestions": [s.__dict__ for s in suggestions],
        }
        await self._persistence.save_with_outbox(request.message_id, response)
        return response
