from django.http import Http404
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from datetime import date
from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from .models import Task
from .serializers import TaskSerializer
from .utils import error_response, get_serializer_error_details, validate_subtasks
from .ai import break_down_task, parse_task_text
from .idempotency import (get_idempotency_response, store_idempotency_response)
from .pagination import TaskPagination

# Create your views here.
class TaskViewSet(viewsets.ModelViewSet):

    queryset = Task.objects.all()
    serializer_class = TaskSerializer

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter
    ]

    filterset_fields = [
        "completed",
        "priority",
    ]

    search_fields = [
        "title",
        "description",
    ]

    ordering_fields = [
        "created_at",
        "updated_at",
        "due_date",
        "title",
        "priority",
    ]

    ordering = ["-created_at"]

    # Pagination
    pagination_class = TaskPagination


    @action(detail=False, methods=["get"], url_path=r"priority/(?P<level>[^/.]+)")
    def priority(self, request, level=None):

        priority_field = Task._meta.get_field("priority")

        valid_levels = [
            str(value).lower()
            for value, _label in priority_field.choices
        ]

        if level.lower() not in valid_levels:
            return error_response(
                code="INVALID_PRIORITY",
                message="Invalid priority level.",
                details=[
                    {
                        "field": "priority",
                        "issue": f"Valid levels are: {', '.join(valid_levels)}"
                    }
                ],
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = Task.objects.filter(priority__iexact=level)

        page = self.paginate_queryset(queryset)

        if page is not None:
            serializer = TaskSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = TaskSerializer(queryset, many=True)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


    @action(detail = True, methods=["post"], url_path="breakdown")
    def breakdown(self, request, pk=None):

        cached_response, error_response = get_idempotency_response(request)

        if error_response:
            return error_response

        if cached_response:
            return cached_response
        try:
            parent_task = Task.objects.get(id=pk)
        except Http404:
            return self.not_found_error()
        
        #A subtask cannot be broken down
        if parent_task.parent_id is not None:
            return error_response(
                code="INVALID_OPERATION",
                message="A subtask cannot be broken down",
                details=[
                    {
                        "field": "parent",
                        "issue": "subtasks cannot have their own subtasks"
                    }
                ],
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            generated_subtasks = break_down_task(parent_task)

            if not generated_subtasks:
                return error_response(
                    code="BREAKDOWN_ERROR",
                    message="No subtasks could be generated",
                    details=[
                        {
                            "field": "description",
                            "issue": "No actionable items found"
                        }
                    ],
                    status=status.HTTP_400_BAD_REQUEST
                )
        except Exception:
            return error_response(
                code="BREAKDOWN_ERROR",
                message="Unable to break down task",
                details=[],
                status=status.HTTP_502_BAD_GATEWAY
            )
        # Validate every generated subtask first.
        serializers, errors = validate_subtasks(
            TaskSerializer,
            generated_subtasks
        )

        if errors:
            return error_response(
                code="VALIDATION_ERROR",
                message="Subtask validation failed",
                details=errors,
                status=status.HTTP_400_BAD_REQUEST
            )
        # Save only after every item passes validation.
        with transaction.atomic():

            created_subtasks = [
                serializer.save(parent=parent_task)
                for serializer in serializers
            ]

        response_serializer = TaskSerializer(
            created_subtasks,
            many=True
        )

        response =  Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )
        
        store_idempotency_response(request, response)
        return response

    
    @action(detail=True, methods=["post","get"], url_path="subtasks")
    def subtasks(self, request, pk=None):

        if request.method == "GET":
            try:
                parent_task = Task.objects.get(id=pk)

            except Http404:
                return self.not_found_error()

            subtasks = parent_task.subtasks.all()

            serializer = TaskSerializer(
                subtasks,
                many=True
            )

            return Response(
                serializer.data,
                status=status.HTTP_200_OK
            )
        else:
                    
            text = request.data.get("text")
            try:
                parent_task = Task.objects.get(id=pk)
                
            except Http404:
                return self.not_found_error()
            
            #A subtask connot have its own subtasks.
            if parent_task.parent_id is not None:
                return error_response(
                    code="INVALID_OPERATION",
                    message="A subtask cannot have child tasks",
                    details=[
                        {
                            "field": "parent",
                            "issue": "subtasks cannot have their own subtasks"
                        }
                    ],
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            #Force the parent relationship.
            data = request.data.copy()
            data.pop("parent", None)
            parsed_data = parse_task_text(
                    text=text,
                    today=date.today()
                )
            serializer = TaskSerializer(data=parsed_data)

            if not serializer.is_valid():
                return self.validation_error(serializer=serializer)
            
            serializer.save(parent=parent_task)

            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

    @action(detail=False, methods=["post"], url_path="from-text")
    def from_text(self, request):

        text = request.data.get("text")

        #Setp 1 Parse natural language
        try:
            parsed_data = parse_task_text(
                text=text,
                today=date.today()
            )
        except Exception:
            return error_response(
                code = "PARSING_ERROR",
                message= "Unable to parse task text",
                details=[
                    {
                        "field": "text",
                        "issue" : "Could not iterpret the provided text"
                    }
                ],
                status = status.HTTP_502_BAD_GATEWAY
            )
        #Step 2 Validate parsed data using TaskSerializer
        serializer = TaskSerializer(data= parsed_data)

        if not serializer.is_valid():

            return error_response(
                code="VALIDATION_ERROR",
                message="Parsed task validation failed",
                details=get_serializer_error_details(
                    serializer.errors
                ),
                status=status.HTTP_502_BAD_GATEWAY
            )
        
        cached_response, error_response = get_idempotency_response(request)

        if error_response:
            return error_response

        if cached_response:
            return cached_response
        
        #Step 3 Save only after succesful validation
        serializer.save()

        
        response = Response(
            serializer.data,
            status = status.HTTP_201_CREATED
        )

        store_idempotency_response(request, response)
        return response

    def validation_error(self, serializer):
        return error_response(
            code="VALIDATION_ERROR",
            message="Validation failed",
            details=get_serializer_error_details(
                serializer.errors
            ),
            status=status.HTTP_400_BAD_REQUEST
        )

    def not_found_error(self):
        return error_response(
            code="NOT_FOUND",
            message="Task not found",
            details=[],
            status=status.HTTP_404_NOT_FOUND
        )

    def create(self, request, *args, **kwargs):

        cached_response, error_response = get_idempotency_response(request)

        if error_response:
            return error_response

        if cached_response:
            return cached_response
        
        serializer = TaskSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()

            response = Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )
        
            store_idempotency_response(request, response)
            return response

        return self.validation_error(serializer)

    def update(self, request, pk = None):

        try:
            instance = Task.objects.get(id=pk)
            serializer = TaskSerializer(
                instance,
                data=request.data
            )

            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)

        except Http404:
            return self.not_found_error()

        return self.validation_error(serializer)

    def destroy(self, request, pk = None):

        try:
            instance = Task.objects.get(id=pk)
        except Http404:
            return self.not_found_error()

        instance.delete()

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )