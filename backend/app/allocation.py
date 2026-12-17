def calculate_allocation(available: int, requested: int) -> dict:
    """Pure allocation rule; inventory writes are handled transactionally by the repository."""
    if available < 0 or requested < 1:
        raise ValueError("available must be non-negative and requested must be positive")
    allocated = min(available, requested)
    remaining = requested - allocated
    status = "ALLOCATED" if remaining == 0 else ("PARTIALLY_ALLOCATED" if allocated else "PENDING")
    return {"allocated_quantity": allocated, "remaining_quantity": remaining, "status": status}
