import pytest
from app.allocation import calculate_allocation

@pytest.mark.parametrize("available,requested,expected", [
    (500, 120, (120, 0, "ALLOCATED")),
    (380, 450, (380, 70, "PARTIALLY_ALLOCATED")),
    (0, 40, (0, 40, "PENDING")),
])
def test_allocation(available, requested, expected):
    result = calculate_allocation(available, requested)
    assert (result["allocated_quantity"], result["remaining_quantity"], result["status"]) == expected

def test_rejects_negative_inventory():
    with pytest.raises(ValueError):
        calculate_allocation(-1, 4)
