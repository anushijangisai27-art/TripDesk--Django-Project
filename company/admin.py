from django.contrib import admin

from .models import Department, Employee, EmployeeProfile, Project


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "position", "department")
    list_filter = ("department",)
    search_fields = ("name", "email", "position")


@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = ("employee", "joining_date")
    search_fields = ("employee__name", "employee__email")


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "end_date")
    search_fields = ("name",)
    filter_horizontal = ("employees",)
