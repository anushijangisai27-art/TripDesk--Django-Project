from rest_framework import serializers

from .models import Department, Employee, EmployeeProfile, Project


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ("id", "name", "description", "created_at")
        read_only_fields = ("id", "created_at")


class EmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = ("id", "name", "email", "phone", "position", "department")
        read_only_fields = ("id",)


class EmployeeProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeProfile
        fields = ("id", "employee", "address", "date_of_birth", "joining_date")
        read_only_fields = ("id",)


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ("id", "name", "description", "employees", "start_date", "end_date")
        read_only_fields = ("id",)
