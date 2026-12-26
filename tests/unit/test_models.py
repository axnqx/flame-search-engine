from datetime import date
import pytest
from pydantic import ValidationError
from app.models import FindResponse, InspectResponse, OpenResponse


def test_search_result_requires_http_url_and_bounded_trust():
    with pytest.raises(ValidationError):
        FindResponse.model_validate({"results": [{"url": "file:///tmp/a", "title": "x", "date": None, "trust": 0.5, "why": "x"}]})
    with pytest.raises(ValidationError):
        FindResponse.model_validate({"results": [{"url": "https://example.org", "title": "x", "date": None, "trust": 1.1, "why": "x"}]})


def test_inspect_rejects_duplicate_or_invalid_slices():
    base = {"slice_id": "same", "kind": "section", "title": "Section", "tokens": 1}
    with pytest.raises(ValidationError):
        InspectResponse.model_validate({"outline": [base, base], "warnings": []})
    with pytest.raises(ValidationError):
        InspectResponse.model_validate({"outline": [{**base, "tokens": -1}], "warnings": []})


def test_open_response_has_supported_date_and_kind():
    response = OpenResponse.model_validate({"slice_id": "s1", "kind": "table", "content": "A | B", "date": date(2025, 1, 1), "warnings": []})
    assert response.date.isoformat() == "2025-01-01"
