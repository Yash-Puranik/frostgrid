import json
from app.repository import FrostGridRepository


def lambda_handler(event, context):
    failures = []
    repository = FrostGridRepository()
    for record in event.get("Records", []):
        try:
            body = json.loads(record.get("body", "{}"))
            detail = json.loads(body.get("detail", "{}")) if isinstance(body.get("detail"), str) else body.get("detail", body)
            request_id = detail.get("request_id")
            if not request_id:
                raise ValueError("request_id missing from event")
            repository.mark_processed(request_id)
        except Exception:
            failures.append({"itemIdentifier": record.get("messageId")})
    return {"batchItemFailures": failures}
