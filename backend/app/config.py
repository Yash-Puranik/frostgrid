"""Environment-backed configuration for FrostGrid."""
import os

from dotenv import load_dotenv
load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "us-east-1"))
AWS_ENDPOINT_URL = os.getenv("AWS_ENDPOINT_URL")
INVENTORY_TABLE = os.getenv("INVENTORY_TABLE", "FrostGridInventory")
REQUESTS_TABLE = os.getenv("REQUESTS_TABLE", "FrostGridRequests")
EVENT_BUS_NAME = os.getenv("EVENT_BUS_NAME", "frostgrid-events")
