from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny

from .serializers import RegisterSerializer


class RegisterUserAPI(CreateAPIView):
    """Register a user and return HTTP 201 when successful."""

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
