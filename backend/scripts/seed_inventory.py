"""Insert deterministic demo inventory. Safe to run repeatedly."""
import boto3
from app import config

SEED = [
    ("blankets", 500), ("food_kits", 850), ("water_cases", 1200),
    ("medical_kits", 160), ("hygiene_kits", 420),
]


def main():
    db = boto3.resource("dynamodb", region_name=config.AWS_REGION, endpoint_url=config.AWS_ENDPOINT_URL,
        aws_access_key_id="test", aws_secret_access_key="test")
    table = db.Table(config.INVENTORY_TABLE)
    for resource_type, quantity in SEED:
        table.put_item(Item={"resource_type": resource_type, "total_quantity": quantity,
                             "reserved_quantity": 0, "updated_at": "2026-12-17T00:00:00+00:00"})
    print(f"Seeded {len(SEED)} inventory categories.")


if __name__ == "__main__":
    main()
