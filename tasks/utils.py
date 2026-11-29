from rest_framework.response import Response

def validate_subtasks(serializer_class, subtasks):
    """
    Validate all generated subtask dictionaries.

    Returns:
        (serializers, errors)
    """

    serializers = []
    errors = []

    for index, subtask_data in enumerate(subtasks):
        
        serializer = serializer_class(data=subtask_data)
        if not serializer.is_valid():

            item_errors = get_serializer_error_details(
                serializer.errors
            )

            for error in item_errors:
                error["field"] = (
                    f"subtasks[{index}].{error['field']}"
                )
            errors.extend(item_errors)
        serializers.append(serializer)
    return serializers, errors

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