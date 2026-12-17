import pytest
from app.validation import validate_request
from app.errors import ValidationError

def test_valid_request():
    result = validate_request({"centre_id": "PUNE-01", "resource_type": "blankets", "requested_quantity": 120})
    assert result["priority"] == "standard"

def test_rejects_unknown_resource():
    with pytest.raises(ValidationError):
        validate_request({"centre_id": "PUNE-01", "resource_type": "cars", "requested_quantity": 2})

def test_rejects_boolean_quantity():
    with pytest.raises(ValidationError):
        validate_request({"centre_id": "PUNE-01", "resource_type": "blankets", "requested_quantity": True})
