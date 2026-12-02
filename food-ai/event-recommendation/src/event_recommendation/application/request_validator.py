from uuid import UUID
from event_recommendation.domain.models import RecommendationRequest

class RequestValidator:
    def parse(self, message: dict) -> RecommendationRequest:
        if message.get("messageType") != "EventRecommendationRequested" or message.get("version") != 1:
            raise ValueError("Unsupported recommendation message type or version.")
        payload = message.get("payload") or {}
        try:
            message_id = str(UUID(str(message["messageId"])))
            correlation_id = str(UUID(str(message["correlationId"])))
            client_id = int(payload["clientId"])
            budget = float(payload["budget"])
            city = str(payload["city"]).strip()
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Invalid recommendation request envelope or payload.") from exc
        if client_id <= 0 or budget <= 0 or not city or len(city) > 120:
            raise ValueError("clientId, positive budget and city are required.")
        return RecommendationRequest(message_id, correlation_id, client_id, budget, city)
