import pytest
from pydantic import ValidationError

from command_descriptions.schemas import SubmitDescriptionRequest


def test_description_is_trimmed_and_whitespace_collapsed():
    request = SubmitDescriptionRequest(clientId=2, ownerId=1, description="  no onions\n extra sauce ")
    assert request.description == "no onions extra sauce"


def test_blank_description_is_rejected():
    with pytest.raises(ValidationError):
        SubmitDescriptionRequest(clientId=2, ownerId=1, description="   ")


def test_non_positive_ids_are_rejected():
    with pytest.raises(ValidationError):
        SubmitDescriptionRequest(clientId=0, ownerId=1, description="Please prepare this.")
