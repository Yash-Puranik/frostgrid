"""Application tier: orchestration and business rules."""
import json
import uuid
import boto3
from . import config
from .errors import ValidationError
from .validation import validate_request
from .repository import FrostGridRepository


def _event_client():
    return boto3.client("events", region_name=config.AWS_REGION, endpoint_url=config.AWS_ENDPOINT_URL)


class FrostGridService:
    def __init__(self, repository=None, event_client=None):
        self.repository = repository or FrostGridRepository()
        self.events = event_client

    def dashboard(self):
        inventory = self.repository.list_inventory()
        requests = self.repository.list_requests(8)
        total_available = sum(int(x["available_quantity"]) for x in inventory)
        total_reserved = sum(int(x["reserved_quantity"]) for x in inventory)
        return {"inventory": inventory, "recent_requests": requests,
                "metrics": {"resource_types": len(inventory), "available_units": total_available,
                            "reserved_units": total_reserved, "active_requests": sum(1 for r in requests if r["status"] != "ALLOCATED")}}

    def submit_request(self, payload, request_id=None):
        details = validate_request(payload)
        request_id = request_id or str(uuid.uuid4())
        record = self.repository.create_request(request_id, details, None)
        if record.get("background_processing_status") == "QUEUED":
            try:
                client = self.events or _event_client()
                client.put_events(Entries=[{"EventBusName": config.EVENT_BUS_NAME,
                    "Source": "frostgrid.requests", "DetailType": "ResourceAllocated",
                    "Detail": json.dumps({"request_id": request_id, "resource_type": record["resource_type"],
                                           "allocated_quantity": int(record["allocated_quantity"]), "status": record["status"]})}])
            except Exception:
                # The committed request remains valid; the event can be retried by an operator/reconciler.
                record["event_publish_status"] = "PENDING_RETRY"
        return record
