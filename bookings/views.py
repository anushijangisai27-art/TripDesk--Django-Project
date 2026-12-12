from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from home.models import Destination
from .forms import BookingForm, StaffBookingForm
from .models import Booking
from .permissions import is_staff_user, staff_required


@login_required
def create_booking(request, destination_slug):
    """Create a booking for the signed-in customer."""
    destination = get_object_or_404(Destination, slug=destination_slug)
    form = BookingForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        booking = form.save(commit=False)
        booking.user = request.user
        booking.destination = destination
        booking.save()
        messages.success(request, "Your booking request has been submitted.")
        return redirect("bookings:my_bookings")

    from home.views import destination_detail

    response = destination_detail(request, destination.slug, booking_form=form)
    if request.method == "POST":
        response.status_code = 400
    return response


@login_required
def my_bookings(request):
    """Show customers only their own bookings; staff can review all bookings."""
    bookings = Booking.objects.select_related(
        "destination", "assigned_to", "user"
    )
    if not is_staff_user(request.user):
        bookings = bookings.filter(user=request.user)
    return render(request, "bookings/my_bookings.html", {"bookings": bookings})


@login_required
@require_POST
def cancel_booking(request, booking_id):
    """Allow a customer to cancel only their own pending booking."""
    booking = get_object_or_404(
        Booking.objects.filter(user=request.user),
        pk=booking_id,
    )
    if booking.status != Booking.Status.PENDING:
        messages.error(request, "Only pending bookings can be cancelled.")
    else:
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status"])
        messages.success(request, "Your booking has been cancelled.")
    return redirect("bookings:my_bookings")


@login_required
@staff_required
def staff_bookings(request):
    """Show all bookings to staff and provide status/assignment controls."""
    bookings = list(
        Booking.objects.select_related("destination", "assigned_to", "user")
    )
    booking_forms = [
        (booking, StaffBookingForm(instance=booking))
        for booking in bookings
    ]
    return render(
        request,
        "bookings/staff_bookings.html",
        {"booking_forms": booking_forms},
    )


@login_required
@staff_required
@require_POST
def update_booking(request, booking_id):
    """Update booking status or employee assignment for authorized staff."""
    booking = get_object_or_404(Booking, pk=booking_id)
    form = StaffBookingForm(request.POST, instance=booking)
    if form.is_valid():
        form.save()
        messages.success(request, f"Booking #{booking.pk} was updated.")
        return redirect("bookings:staff_bookings")

    bookings = list(
        Booking.objects.select_related("destination", "assigned_to", "user")
    )
    booking_forms = [
        (
            item,
            form if item.pk == booking.pk else StaffBookingForm(instance=item),
        )
        for item in bookings
    ]
    return render(
        request,
        "bookings/staff_bookings.html",
        {
            "booking_forms": booking_forms,
            "invalid_booking_id": booking.pk,
        },
        status=400,
    )
