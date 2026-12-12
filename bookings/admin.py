from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "destination",
        "travel_date",
        "number_of_people",
        "total_price",
        "status",
        "assigned_to",
        "created_at",
    )
    list_filter = ("status", "travel_date", "created_at", "destination__country")
    search_fields = (
        "user__username",
        "user__email",
        "destination__name",
        "assigned_to__name",
    )
    autocomplete_fields = ("user", "destination", "assigned_to")
