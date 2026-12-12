from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.shortcuts import render
from django.utils import timezone

from bookings.models import Booking
from bookings.permissions import staff_required
from home.models import Destination, Enquiry
from .models import Employee


@login_required
@staff_required
def staff_dashboard(request):
    """Show aggregate travel and enquiry metrics to staff."""
    current_date = timezone.localdate()
    booking_metrics = Booking.objects.aggregate(
        total_bookings=Count("id"),
        bookings_this_month=Count(
            "id",
            filter=Q(
                created_at__year=current_date.year,
                created_at__month=current_date.month,
            ),
        ),
        confirmed_revenue=Coalesce(
            Sum("total_price", filter=Q(status=Booking.Status.CONFIRMED)),
            Value(Decimal("0.00")),
        ),
    )

    booking_counts = {
        row["status"]: row["total"]
        for row in Booking.objects.values("status").annotate(total=Count("id"))
    }
    bookings_per_status = [
        {
            "status": value,
            "label": label,
            "count": booking_counts.get(value, 0),
        }
        for value, label in Booking.Status.choices
    ]
    top_destinations = Destination.objects.annotate(
        booking_count=Count("bookings")
    ).filter(booking_count__gt=0).order_by("-booking_count", "name")[:5]
    employees = Employee.objects.annotate(
        pending_enquiries=Count(
            "assigned_enquiries",
            filter=Q(assigned_enquiries__status=Enquiry.Status.NEW),
        )
    ).order_by("-pending_enquiries", "name")
    unassigned_pending_enquiries = Enquiry.objects.filter(
        status=Enquiry.Status.NEW,
        assigned_to__isnull=True,
    ).count()

    return render(
        request,
        "company/staff_dashboard.html",
        {
            **booking_metrics,
            "bookings_per_status": bookings_per_status,
            "top_destinations": top_destinations,
            "employees": employees,
            "unassigned_pending_enquiries": unassigned_pending_enquiries,
        },
    )
