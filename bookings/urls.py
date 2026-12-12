from django.urls import path

from . import views

app_name = "bookings"

urlpatterns = [
    path("", views.my_bookings, name="my_bookings"),
    path("create/<slug:destination_slug>/", views.create_booking, name="create"),
    path("<int:booking_id>/cancel/", views.cancel_booking, name="cancel"),
    path("staff/", views.staff_bookings, name="staff_bookings"),
    path(
        "staff/<int:booking_id>/update/",
        views.update_booking,
        name="update",
    ),
]
