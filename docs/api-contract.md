# API contract

All responses are JSON. API Gateway should use Lambda proxy integration.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/dashboard` | Dashboard metrics, inventory and recent requests |
| GET | `/inventory` | Inventory list |
| GET | `/requests` | Recent request list |
| POST | `/requests` | Create an allocation request |

POST `/requests` accepts `centre_id`, `resource_type`, `requested_quantity`, and optional `priority` (`standard`, `urgent`, `critical`). `Idempotency-Key` is an optional request header. Valid resource types: `blankets`, `food_kits`, `water_cases`, `medical_kits`, `hygiene_kits`.
