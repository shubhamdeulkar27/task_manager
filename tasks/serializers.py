from rest_framework import serializers
from .models import Task

class StrictBooleanField(serializers.BooleanField):
    
    default_error_messages = {
        "invalid":"must be a boolean"
    }

    def to_internal_value(self, data):
        if not isinstance(data,bool):
            self.fail("invalid")
        return super().to_internal_value(data)

class TaskSerializer(serializers.ModelSerializer):

    title = serializers.CharField(
        max_length = 200,
        allow_blank = False,
        trim_whitespace = True,
        error_messages = {
            "blank":"must not be empty",
            "required":"must not be empty"
        }
    )

    description = serializers.CharField(
        allow_blank = False,
        trim_whitespace = True,
        error_messages={
            "blank": "must not be empty",
            "required": "must not be empty"
        }
    )

    # completed = StrictBooleanField()

    due_date = serializers.DateField(
        required = False,
        allow_null = True,
        input_formats = ["%Y-%m-%d"],
        error_messages = {
            "invalid": "must be a valid date in YYYY-MM-DD format"
        }
    )

    # priority = serializers.ChoiceField(
    #     choices=["low", "medium", "high"]
    # )

    class Meta:
        model = Task
        fields = '__all__'