from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from company.api_permissions import IsTripDeskStaff
from .models import Booking
from .serializers import BookingSerializer


class BookingViewSet(viewsets.ModelViewSet):
    serializer_class = BookingSerializer
    queryset = Booking.objects.select_related(
        "user",
        "destination",
        "assigned_to",
    )

    def get_queryset(self):
        bookings = super().get_queryset()
        if IsTripDeskStaff().has_permission(self.request, self):
            return bookings
        return bookings.filter(user=self.request.user)

    def get_permissions(self):
        if self.action in ("list", "retrieve", "create"):
            return [IsAuthenticated()]
        return [IsTripDeskStaff()]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
