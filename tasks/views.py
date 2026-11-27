from django.http import Http404
from rest_framework import viewsets, status
from rest_framework.response import Response

from .models import Task
from .serializers import TaskSerializer
from .utils import error_response, get_serializer_error_details

# Create your views here.
class TaskViewSet(viewsets.ModelViewSet):

    queryset = Task.objects.all()
    serializer_class = TaskSerializer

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

        serializer = TaskSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()

            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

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