from django.urls import path

from .api_views import RegisterUserAPI

urlpatterns = [
    path("register/", RegisterUserAPI.as_view(), name="api-register"),
]
