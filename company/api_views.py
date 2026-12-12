from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, extend_schema_view

from .api_permissions import IsTripDeskStaff
from .models import Department, Employee, EmployeeProfile, Project
from .serializers import (
    DepartmentSerializer,
    EmployeeProfileSerializer,
    EmployeeSerializer,
    ProjectSerializer,
)


@extend_schema_view(
    get=extend_schema(
        operation_id="company_department_list",
        responses=DepartmentSerializer(many=True),
    ),
    post=extend_schema(
        operation_id="company_department_create",
        request=DepartmentSerializer,
        responses={201: DepartmentSerializer, 400: DepartmentSerializer},
    ),
)
class DepartmentAPI(APIView):
    """List departments or create one with standard REST status codes."""

    permission_classes = [IsTripDeskStaff]

    def get(self, request):
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(Department.objects.all(), request, view=self)
        serializer = DepartmentSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = DepartmentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema_view(
    get=extend_schema(operation_id="company_department_retrieve", responses=DepartmentSerializer),
    put=extend_schema(
        operation_id="company_department_update",
        request=DepartmentSerializer,
        responses=DepartmentSerializer,
    ),
    patch=extend_schema(
        operation_id="company_department_partial_update",
        request=DepartmentSerializer,
        responses=DepartmentSerializer,
    ),
    delete=extend_schema(
        operation_id="company_department_delete",
        responses={204: None},
    ),
)
class DepartmentDetailAPI(APIView):
    """Read, update, or delete one department."""

    permission_classes = [IsTripDeskStaff]

    def get_object(self, pk):
        return get_object_or_404(Department, pk=pk)

    def get(self, request, pk):
        return Response(DepartmentSerializer(self.get_object(pk)).data)

    def put(self, request, pk):
        return self.update(request, pk, partial=False)

    def patch(self, request, pk):
        return self.update(request, pk, partial=True)

    def update(self, request, pk, partial):
        serializer = DepartmentSerializer(
            self.get_object(pk),
            data=request.data,
            partial=partial,
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        self.get_object(pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.select_related("department")
    serializer_class = EmployeeSerializer
    permission_classes = [IsTripDeskStaff]


class EmployeeProfileViewSet(viewsets.ModelViewSet):
    queryset = EmployeeProfile.objects.select_related("employee")
    serializer_class = EmployeeProfileSerializer
    permission_classes = [IsTripDeskStaff]


class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.prefetch_related("employees")
    serializer_class = ProjectSerializer
    permission_classes = [IsTripDeskStaff]
