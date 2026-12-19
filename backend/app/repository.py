"""DynamoDB persistence boundary (data tier)."""
from datetime import datetime, timezone
from decimal import Decimal
import boto3
from boto3.dynamodb.conditions import Key
from . import config
from .errors import ConflictError, NotFoundError


def _now():
    return datetime.now(timezone.utc).isoformat()


def dynamodb_resource():
    return boto3.resource("dynamodb", region_name=config.AWS_REGION, endpoint_url=config.AWS_ENDPOINT_URL)


class FrostGridRepository:
    def __init__(self, resource=None):
        self.db = resource or dynamodb_resource()
        self.inventory = self.db.Table(config.INVENTORY_TABLE)
        self.requests = self.db.Table(config.REQUESTS_TABLE)

    def get_inventory_item(self, resource_type):
        result = self.inventory.get_item(Key={"resource_type": resource_type}).get("Item")
        if not result:
            raise NotFoundError(f"No inventory record exists for {resource_type}.")
        return result

    def list_inventory(self):
        items = self.inventory.scan().get("Items", [])
        for item in items:
            item["available_quantity"] = int(item.get("total_quantity", 0)) - int(item.get("reserved_quantity", 0))
        return sorted(items, key=lambda x: x["resource_type"])

    def list_requests(self, limit=30):
        items = self.requests.scan(Limit=limit).get("Items", [])
        return sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)

    def get_request(self, request_id):
        item = self.requests.get_item(Key={"request_id": request_id}).get("Item")
        if not item:
            raise NotFoundError("Request not found.")
        return item

    
    def create_request(self, request_id, details, allocation):
        existing = self.requests.get_item(
            Key={"request_id": request_id}
        ).get("Item")

        if existing:
            return existing

        for _ in range(5):
            item = self.get_inventory_item(details["resource_type"])

            total = int(item["total_quantity"])
            reserved = int(item["reserved_quantity"])
            available = total - reserved

            allocated = min(available, details["requested_quantity"])
            remaining = details["requested_quantity"] - allocated

            status = (
                "ALLOCATED" if remaining == 0
                else "PARTIALLY_ALLOCATED" if allocated
                else "PENDING"
            )

            now = _now()

            record = {
                "request_id": request_id,
                **details,
                "allocated_quantity": allocated,
                "remaining_quantity": remaining,
                "status": status,
                "background_processing_status": "QUEUED",
                "created_at": now,
                "updated_at": now
            }
            client = self.db.meta.client

            print("DEBUG INVENTORY TABLE:", self.inventory.name)
            print("DEBUG REQUEST TABLE:", self.requests.name)
            print("DEBUG RESOURCE TYPE:", repr(details["resource_type"]))
            print("DEBUG INVENTORY KEY:", {
                "resource_type": {"S": details["resource_type"]}
            })
            print("DEBUG DYNAMODB ENDPOINT:", client.meta.endpoint_url)

            print(
                "DEBUG INVENTORY SCHEMA:",
                client.describe_table(
                    TableName=self.inventory.name
                )["Table"]["KeySchema"]
            )
            try:
                self.db.meta.client.transact_write_items(
                    TransactItems=[
                        {
                            "Update": {
                                "TableName": self.inventory.name,
                                "Key": {
                                    "resource_type": {
                                        "S": details["resource_type"]
                                    }
                                },
                                "UpdateExpression": (
                                    "SET reserved_quantity = :next, updated_at = :now"
                                ),
                                "ConditionExpression": (
                                    "total_quantity = :total "
                                    "AND reserved_quantity = :reserved"
                                ),
                                "ExpressionAttributeValues": {
                                    ":next": {"N": str(reserved + allocated)},
                                    ":total": {"N": str(total)},
                                    ":reserved": {"N": str(reserved)},
                                    ":now": {"S": now}
                                }
                            }
                        },
                        {
                            "Put": {
                                "TableName": self.requests.name,
                                "Item": _to_attribute_map(record),
                                "ConditionExpression": "attribute_not_exists(request_id)"
                            }
                        }
                    ]
                )
                return record

            except self.db.meta.client.exceptions.TransactionCanceledException as exc:
                reasons = exc.response.get("CancellationReasons", [])
                print("TRANSACTION CANCELLATION DETAILS:", reasons)

                existing = self.requests.get_item(
                    Key={"request_id": request_id}
                ).get("Item")

                if existing:
                    return existing

                
                if any(r.get("Code") == "ValidationError" for r in reasons):
                    raise

                if not any(
                    r.get("Code") in ("ConditionalCheckFailed", "TransactionConflict")
                    for r in reasons
                ):
                    raise

        raise ConflictError("Inventory changed repeatedly. Please retry this request.")

    def mark_processed(self, request_id):
        self.requests.update_item(Key={"request_id": request_id},
            UpdateExpression="SET background_processing_status = :done, updated_at = :now",
            ExpressionAttributeValues={":done": "PROCESSED", ":now": _now()})


def _to_attribute_map(value):
    from boto3.dynamodb.types import TypeSerializer
    serializer = TypeSerializer()
    return {k: serializer.serialize(v) for k, v in value.items()}
