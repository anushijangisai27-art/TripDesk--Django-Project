from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from company.api_permissions import IsTripDeskStaff
from .models import Destination, Enquiry
from .serializers import DestinationSerializer, EnquirySerializer


class DestinationViewSet(viewsets.ModelViewSet):
    queryset = Destination.objects.all()
    serializer_class = DestinationSerializer

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        return [IsTripDeskStaff()]


class EnquiryViewSet(viewsets.ModelViewSet):
    queryset = Enquiry.objects.select_related("destination", "assigned_to")
    serializer_class = EnquirySerializer
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_permissions(self):
        if self.action == "create":
            return [AllowAny()]
        return [IsTripDeskStaff()]
