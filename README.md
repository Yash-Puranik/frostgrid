# FrostGrid — application source (v2)

FrostGrid is a resource coordination platform for a shared relief inventory. It supports inventory visibility, allocation requests, partial fulfilment and asynchronous follow-up processing.

This archive contains **application/software source only**. It intentionally excludes Dockerfiles, Docker Compose, Terraform, GitHub Actions workflows, cloud deployment manifests and secrets. Those remain your infrastructure/DevOps work.

## Three-tier design

1. **Presentation tier:** `frontend/` — responsive browser-based operations console (dependency-free JavaScript). It starts in demo mode so the interface can be explored without AWS.
2. **Application tier:** `backend/central_lambda/` and `backend/app/service.py` — HTTP routing, validation, allocation orchestration and event publication.
3. **Data tier:** `backend/app/repository.py` — DynamoDB persistence, conditional transactions, idempotency and query operations.

The background Lambda consumes SQS messages and marks requests as processed. EventBridge independently routes allocation events to SNS and SQS.

## Run the frontend

Requires Node.js 20+.

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. The console uses demonstration data by default. To connect it to the API, set `window.FROSTGRID_API_BASE` before `app.js` loads in `frontend/public/index.html`, for example:

```html
<script>window.FROSTGRID_API_BASE = 'http://localhost:4566/restapis/YOUR_API_ID/_user_request_';</script>
<script src="/app.js"></script>
```

The current API adapter expects `/dashboard` and `/requests` endpoints.

## Run backend unit tests

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest tests/ -v
```

## LocalStack application bootstrap

Start your LocalStack service separately, then export local AWS credentials and endpoint:

```bash
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=us-east-1
export AWS_REGION=us-east-1
export AWS_ENDPOINT_URL=http://localhost:4566
python scripts/provision_localstack.py
python scripts/seed_inventory.py
```

The scripts create the DynamoDB tables, SNS topic, SQS queue and EventBridge bus/rules used by the application. They are bootstrap utilities for local integration testing, not production infrastructure-as-code.

## API contract

- `GET /health` — health response.
- `GET /dashboard` — inventory, recent requests and aggregate metrics.
- `GET /inventory` — inventory categories and available quantities.
- `GET /requests` — recent allocation requests.
- `POST /requests` — submit a request. Optional `Idempotency-Key` header prevents duplicate request creation.

Example body:

```json
{
  "centre_id": "PUNE-01",
  "resource_type": "blankets",
  "requested_quantity": 120,
  "priority": "urgent"
}
```

## Allocation behavior

Inventory is shared across centres. A conditional DynamoDB transaction updates reserved stock and creates the request record atomically. A request can be fully allocated, partially allocated or pending. Unfulfilled quantities remain recorded; this version does not automatically reallocate them later. Priority is stored as request metadata and is not a scheduling algorithm.

## Important reliability boundary

The inventory/request transaction and EventBridge `PutEvents` call are separate operations. The service records a `PENDING_RETRY` hint in its in-memory response if event publication fails, but a durable outbox/reconciliation mechanism is not implemented in this version. Do not describe event delivery as guaranteed until that is added and tested. Likewise, the LocalStack bootstrap creates the service resources but does not package/deploy Lambda functions or configure API Gateway integrations; those are infrastructure/deployment tasks.

## CI compatibility notes

The project retains conventional paths and commands useful to your existing workflows:

- `backend/requirements.txt`
- `backend/tests/`
- `backend/app/`, `backend/central_lambda/`, `backend/background_lambda/`, `backend/scripts/`
- `frontend/package.json`, `frontend/package-lock.json`, `npm ci`, `npm run build`

The frontend build is dependency-free and emits `frontend/dist/`. You can build the Dockerfiles and Compose configuration yourself around these paths.
