from django.utils import timezone
from rest_framework import serializers

from company.api_permissions import IsTripDeskStaff
from .models import Booking


class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = (
            "id",
            "user",
            "destination",
            "travel_date",
            "number_of_people",
            "total_price",
            "status",
            "assigned_to",
            "notes",
            "created_at",
        )
        read_only_fields = ("id", "user", "total_price", "created_at")

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request is None or not IsTripDeskStaff().has_permission(request, None):
            fields["status"].read_only = True
            fields["assigned_to"].read_only = True
        return fields

    def validate_travel_date(self, value):
        if value <= timezone.localdate():
            raise serializers.ValidationError("Travel date must be in the future.")
        return value

    def validate_number_of_people(self, value):
        if not 1 <= value <= 20:
            raise serializers.ValidationError("Choose between 1 and 20 people.")
        return value
