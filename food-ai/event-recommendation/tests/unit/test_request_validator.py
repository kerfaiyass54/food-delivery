from uuid import uuid4
import pytest
from event_recommendation.application.request_validator import RequestValidator

def envelope(budget=60):
    return {"messageType":"EventRecommendationRequested","version":1,
            "messageId":str(uuid4()),"correlationId":str(uuid4()),
            "payload":{"clientId":7,"budget":budget,"city":"Stuttgart"}}

def test_valid_request_is_parsed():
    request = RequestValidator().parse(envelope())
    assert request.client_id == 7
    assert request.city == "Stuttgart"

def test_non_positive_budget_is_rejected():
    with pytest.raises(ValueError):
        RequestValidator().parse(envelope(0))
