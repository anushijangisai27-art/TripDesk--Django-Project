from rest_framework import serializers

from .models import Destination, Enquiry


class DestinationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Destination
        fields = (
            "id",
            "name",
            "slug",
            "country",
            "short_description",
            "description",
            "price",
            "duration_days",
            "image_url",
            "image",
            "featured",
            "created_at",
        )
        read_only_fields = ("id", "created_at")


class EnquirySerializer(serializers.ModelSerializer):
    class Meta:
        model = Enquiry
        fields = (
            "id",
            "name",
            "email",
            "message",
            "destination",
            "assigned_to",
            "status",
            "created_at",
        )
        read_only_fields = ("id", "created_at")

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if self.instance is None or not (
            user
            and (
                user.is_staff
                or user.is_superuser
                or user.groups.filter(name="Staff").exists()
            )
        ):
            fields["assigned_to"].read_only = True
            fields["status"].read_only = True
        return fields
