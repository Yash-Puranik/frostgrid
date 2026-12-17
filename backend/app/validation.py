from .errors import ValidationError

RESOURCE_TYPES = {"blankets", "food_kits", "water_cases", "medical_kits", "hygiene_kits"}


def validate_request(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")
    centre_id = str(payload.get("centre_id", "")).strip()
    resource_type = str(payload.get("resource_type", "")).strip().lower()
    quantity = payload.get("requested_quantity")
    priority = str(payload.get("priority", "standard")).lower()
    if not centre_id or len(centre_id) > 80:
        raise ValidationError("A centre_id between 1 and 80 characters is required.")
    if resource_type not in RESOURCE_TYPES:
        raise ValidationError(f"resource_type must be one of: {', '.join(sorted(RESOURCE_TYPES))}.")
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1 or quantity > 100000:
        raise ValidationError("requested_quantity must be a whole number between 1 and 100000.")
    if priority not in {"standard", "urgent", "critical"}:
        raise ValidationError("priority must be standard, urgent, or critical.")
    return {"centre_id": centre_id, "resource_type": resource_type,
            "requested_quantity": quantity, "priority": priority}
