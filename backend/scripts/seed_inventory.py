"""Insert deterministic demo inventory without overwriting existing records."""
import sys
from datetime import datetime, timezone
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

BACKEND_DIR =   Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import config


SEED = [
    ("blankets", 500),
    ("food_kits", 850),
    ("water_cases", 1200),
    ("medical_kits", 160),
    ("hygiene_kits", 420),
]


def main():
    db = boto3.resource(
        "dynamodb",
        region_name=config.AWS_REGION,
        endpoint_url=config.AWS_ENDPOINT_URL,
        aws_access_key_id="test",
        aws_secret_access_key="test",
    )

    table = db.Table(config.INVENTORY_TABLE)

    inserted = 0
    skipped = 0

    for resource_type, quantity in SEED:
        try:
            table.put_item(
                Item={
                    "resource_type": resource_type,
                    "total_quantity": quantity,
                    "reserved_quantity": 0,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                },
                ConditionExpression="attribute_not_exists(resource_type)",
            )

            inserted += 1
            print(f"Inserted inventory: {resource_type} ({quantity})")

        except ClientError as exc:
            error_code = exc.response["Error"]["Code"]

            if error_code == "ConditionalCheckFailedException":
                skipped += 1
                print(f"Skipped existing inventory: {resource_type}")
            else:
                raise

    print("\nInventory seeding completed.")
    print("Inserted:", inserted)
    print("Skipped:", skipped)


if __name__ == "__main__":
    main()
