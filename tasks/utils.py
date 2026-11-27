from rest_framework.response import Response

def error_response(code, message, details, status):
     return Response(
        {
            "error": {
                "code": str(code),
                "message": str(message),
                "details": details if details is not None else []
            }
        },
        status=status
    )

def get_serializer_error_details(errors):
    details = []

    def flatten_errors(error_dict, prefix=""):
        for field, errors in error_dict.items():
            field_name = f"{prefix}.{field}" if prefix else field

            if isinstance(errors, dict):
                flatten_errors(errors, field_name)

            elif isinstance(errors, (list, tuple)):
                for error in errors:
                    details.append({
                        "field": str(field_name),
                        "issue": str(error)
                    })

            else:
                details.append({
                    "field": str(field_name),
                    "issue": str(errors)
                })

    flatten_errors(errors)

    return details