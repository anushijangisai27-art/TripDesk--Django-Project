from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import (
    DepartmentAPI,
    DepartmentDetailAPI,
    EmployeeProfileViewSet,
    EmployeeViewSet,
    ProjectViewSet,
)

app_name = "company"

router = DefaultRouter()
router.register("employees", EmployeeViewSet)
router.register("profiles", EmployeeProfileViewSet)
router.register("projects", ProjectViewSet)

urlpatterns = [
    path("departments/", DepartmentAPI.as_view(), name="department-list"),
    path("departments/<int:pk>/", DepartmentDetailAPI.as_view(), name="department-detail"),
    path("", include(router.urls)),
]
