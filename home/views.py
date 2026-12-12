from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, FloatField, Q, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import DestinationFilterForm, EnquiryForm, ReviewForm
from .models import Destination, Review


def index(request):
    countries = Destination.objects.order_by("country").values_list(
        "country", flat=True
    ).distinct()
    country_choices = [(country, country) for country in countries]
    filters = DestinationFilterForm(
        request.GET,
        country_choices=country_choices,
    )
    destinations = Destination.objects.annotate(
        average_rating=Coalesce(
            Avg("reviews__rating"),
            Value(0.0),
            output_field=FloatField(),
        ),
        review_count=Count("reviews"),
    ).order_by("name", "pk")
    query = ""
    if filters.is_valid():
        cleaned = filters.cleaned_data
        query = cleaned["q"].strip()
        if query:
            destinations = destinations.filter(
                Q(name__icontains=query) | Q(country__icontains=query)
            )
        if cleaned["country"]:
            destinations = destinations.filter(country=cleaned["country"])
        if cleaned["min_price"] is not None:
            destinations = destinations.filter(price__gte=cleaned["min_price"])
        if cleaned["max_price"] is not None:
            destinations = destinations.filter(price__lte=cleaned["max_price"])
        if cleaned["duration"] is not None:
            destinations = destinations.filter(duration_days=cleaned["duration"])

        sort = cleaned["sort"]
        if sort == "price_asc":
            destinations = destinations.order_by("price", "name")
        elif sort == "price_desc":
            destinations = destinations.order_by("-price", "name")
        elif sort == "newest":
            destinations = destinations.order_by("-created_at", "name")
        elif sort == "top_rated":
            destinations = destinations.order_by("-average_rating", "-review_count", "name")

    paginator = Paginator(destinations, 9)
    page_obj = paginator.get_page(request.GET.get("page"))
    query_params = request.GET.copy()
    query_params.pop("page", None)
    return render(
        request,
        "index.html",
        {
            "destinations": page_obj.object_list,
            "page_obj": page_obj,
            "filters": filters,
            "query": query,
            "query_string": query_params.urlencode(),
        },
    )


def destination_detail(request, slug, booking_form=None, review_form=None):
    destination = get_object_or_404(Destination, slug=slug)
    if booking_form is None:
        from bookings.forms import BookingForm

        booking_form = BookingForm()
    from bookings.models import Booking

    confirmed_booking = False
    existing_review = None
    if request.user.is_authenticated:
        confirmed_booking = Booking.objects.filter(
            user=request.user,
            destination=destination,
            status=Booking.Status.CONFIRMED,
        ).exists()
        existing_review = Review.objects.filter(
            user=request.user,
            destination=destination,
        ).first()

    review_stats = destination.reviews.aggregate(
        average_rating=Avg("rating"),
        review_count=Count("id"),
    )
    return render(
        request,
        "destination_detail.html",
        {
            "destination": destination,
            "booking_form": booking_form,
            "reviews": destination.reviews.select_related("user"),
            "average_rating": review_stats["average_rating"],
            "review_count": review_stats["review_count"],
            "confirmed_booking": confirmed_booking,
            "existing_review": existing_review,
            "review_form": review_form
            if review_form is not None
            else ReviewForm() if confirmed_booking and existing_review is None else None,
        },
    )


@login_required
@require_POST
def submit_review(request, slug):
    """Save a review only when this customer has a confirmed destination booking."""
    destination = get_object_or_404(Destination, slug=slug)
    from bookings.models import Booking

    is_eligible = Booking.objects.filter(
        user=request.user,
        destination=destination,
        status=Booking.Status.CONFIRMED,
    ).exists()
    if not is_eligible:
        raise PermissionDenied

    if Review.objects.filter(user=request.user, destination=destination).exists():
        messages.info(request, "You have already reviewed this destination.")
        return redirect("destination_detail", slug=destination.slug)

    form = ReviewForm(request.POST)
    if form.is_valid():
        try:
            with transaction.atomic():
                review = form.save(commit=False)
                review.user = request.user
                review.destination = destination
                review.save()
        except IntegrityError:
            messages.info(request, "You have already reviewed this destination.")
        else:
            messages.success(request, "Thanks for sharing your review.")
        return redirect("destination_detail", slug=destination.slug)

    response = destination_detail(
        request,
        destination.slug,
        review_form=form,
    )
    response.status_code = 400
    return response


def about(request):
    return render(request, "about.html")


def services(request):
    return index(request)


def contact(request):
    form = EnquiryForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Thanks for getting in touch. Our team will follow up soon.")
        return redirect("contact")
    return render(request, "contact.html", {"form": form})