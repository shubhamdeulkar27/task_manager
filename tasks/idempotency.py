
import json

from rest_framework.response import Response


IDEMPOTENCY_STORE = {}


def get_request_body(request):
    return json.dumps(
        request.data,
        sort_keys=True,
        separators=(",", ":"),
        default=str
    )


def get_idempotency_response(request):
    key = request.headers.get("Idempotency-Key")

    if not key:
        return None, None

    body = get_request_body(request)
    stored = IDEMPOTENCY_STORE.get(key)

    # No previous request with this key
    if stored is None:
        return None, None

    # Same key, different request body
    if stored["body"] != body:
        return None, Response(
            {
                "error": {
                    "code": "IDEMPOTENCY_KEY_REUSED",
                    "message": "Idempotency-Key was already used with a different request body.",
                    "details": [
                        {
                            "field": "Idempotency-Key",
                            "issue": "Use a new key for a different request body."
                        }
                    ]
                }
            },
            status=422
        )

    # Same key, same request body
    response_data = stored["response"]

    return Response(
        response_data["data"],
        status=response_data["status"]
    ), None


def store_idempotency_response(request, response):
    key = request.headers.get("Idempotency-Key")

    if not key:
        return

    if not 200 <= response.status_code < 300:
        return

    IDEMPOTENCY_STORE[key] = {
        "body": get_request_body(request),
        "response": {
            "data": response.data,
            "status": response.status_code
        }
    }
