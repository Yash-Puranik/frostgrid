import json
from app.service import FrostGridService
from app.errors import FrostGridError


def _response(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Idempotency-Key", "Access-Control-Allow-Methods": "GET,POST,OPTIONS"},
            "body": json.dumps(body, default=str)}


def lambda_handler(event, context):
    method = event.get("httpMethod", "GET")
    path = event.get("path", "/")
    if method == "OPTIONS":
        return _response(204, {})
    service = FrostGridService()
    try:
        if method == "GET" and path.endswith("/health"):
            return _response(200, {"status": "healthy", "service": "frostgrid-api"})
        if method == "GET" and path.endswith("/dashboard"):
            return _response(200, service.dashboard())
        if method == "GET" and path.endswith("/inventory"):
            return _response(200, {"items": service.repository.list_inventory()})
        if method == "GET" and path.endswith("/requests"):
            return _response(200, {"items": service.repository.list_requests()})
        if method == "POST" and path.endswith("/requests"):
            payload = json.loads(event.get("body") or "{}")
            request_id = (event.get("headers") or {}).get("Idempotency-Key")
            return _response(201, {"request": service.submit_request(payload, request_id)})
        return _response(404, {"error": "Route not found."})
    except FrostGridError as exc:
        return _response(400, {"error": str(exc)})
    except (ValueError, json.JSONDecodeError) as exc:
        return _response(400, {"error": str(exc)})
    except Exception:
        return _response(500, {"error": "Unexpected server error."})
