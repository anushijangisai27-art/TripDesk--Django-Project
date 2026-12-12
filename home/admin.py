from django.contrib import admin
from .models import Destination, Enquiry, Review


@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
    list_display = ("name", "country", "price", "duration_days", "featured", "created_at")
    list_filter = ("country", "featured")
    search_fields = ("name", "country")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "destination", "assigned_to", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = (
        "name",
        "email",
        "message",
        "destination__name",
        "assigned_to__name",
    )


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("user", "destination", "rating", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("user__username", "destination__name", "comment")
