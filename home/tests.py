from datetime import timedelta
from decimal import Decimal
from io import BytesIO
from tempfile import TemporaryDirectory

from PIL import Image
from django.contrib.auth.models import Group, User
from django.core.files.base import ContentFile
from django.test import TestCase
from django.test import override_settings
from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from company.models import Department, Employee
from .models import Destination, Enquiry, Review


class DestinationPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.destination = Destination.objects.create(
            name="Sample Bay",
            slug="sample-bay",
            country="Example",
            short_description="A quiet place by the sea.",
            description="A longer description for the sample destination.",
            price="250.00",
            duration_days=4,
            image_url="https://example.com/sample-bay.jpg",
            featured=True,
        )
        Destination.objects.create(
            name="Hill Town",
            slug="hill-town",
            country="Example",
            short_description="A small town in the hills.",
            description="A longer description for the hill town.",
            price="180.00",
            duration_days=3,
            image_url="https://example.com/hill-town.jpg",
        )

    def test_homepage_lists_destinations(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sample Bay")
        self.assertContains(response, "Hill Town")

    def test_search_filters_by_destination_or_country(self):
        response = self.client.get("/", {"q": "Hill"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Hill Town")
        self.assertNotContains(response, "Sample Bay")

    def test_destination_detail_shows_trip_information(self):
        response = self.client.get("/destinations/sample-bay/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "A quiet place by the sea.")
        self.assertContains(response, "$250.00")
        self.assertContains(response, "https://example.com/sample-bay.jpg")

    def test_unknown_destination_returns_404(self):
        response = self.client.get("/destinations/not-a-place/")

        self.assertEqual(response.status_code, 404)


class EnquiryFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.destination = Destination.objects.create(
            name="Enquiry Bay",
            slug="enquiry-bay",
            country="Example",
            short_description="An example destination.",
            description="A longer example description.",
            price="100.00",
            duration_days=3,
            image_url="https://example.com/enquiry-bay.jpg",
        )

    def test_contact_page_saves_enquiry_and_optional_destination(self):
        response = self.client.post(
            reverse("contact"),
            {
                "name": "Alex Traveler",
                "email": "alex@example.com",
                "destination": self.destination.pk,
                "message": "Please send trip details.",
            },
        )

        self.assertRedirects(response, reverse("contact"))
        enquiry = Enquiry.objects.get()
        self.assertEqual(enquiry.name, "Alex Traveler")
        self.assertEqual(enquiry.destination, self.destination)
        self.assertEqual(enquiry.status, Enquiry.Status.NEW)

    def test_contact_page_accepts_enquiry_without_destination(self):
        response = self.client.post(
            reverse("contact"),
            {
                "name": "Taylor",
                "email": "taylor@example.com",
                "destination": "",
                "message": "I'd like help choosing a trip.",
            },
        )

        self.assertRedirects(response, reverse("contact"))
        self.assertIsNone(Enquiry.objects.get().destination)

    def test_contact_page_shows_validation_errors(self):
        response = self.client.post(
            reverse("contact"),
            {"name": "", "email": "not-an-email", "message": ""},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Enquiry.objects.count(), 0)
        self.assertContains(response, "This field is required.")


class ReviewWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.destination = Destination.objects.create(
            name="Review Bay",
            slug="review-bay",
            country="Example",
            short_description="A reviewable trip.",
            description="A longer example description.",
            price="200.00",
            duration_days=3,
            image_url="https://example.com/review-bay.jpg",
        )
        cls.customer = User.objects.create_user(
            username="reviewer",
            email="reviewer@example.com",
            password="Secure-pass-456!",
        )
        cls.other_customer = User.objects.create_user(
            username="other-reviewer",
            email="other-reviewer@example.com",
            password="Secure-pass-456!",
        )
        Booking.objects.create(
            user=cls.customer,
            destination=cls.destination,
            travel_date=timezone.localdate() + timedelta(days=14),
            number_of_people=1,
            status=Booking.Status.CONFIRMED,
        )
        Booking.objects.create(
            user=cls.other_customer,
            destination=cls.destination,
            travel_date=timezone.localdate() + timedelta(days=30),
            number_of_people=1,
            status=Booking.Status.PENDING,
        )

    def test_customer_without_confirmed_booking_cannot_review(self):
        self.client.force_login(self.other_customer)

        response = self.client.post(
            reverse("submit_review", args=[self.destination.slug]),
            {"rating": 5, "comment": "Great trip."},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Review.objects.count(), 0)

    def test_confirmed_customer_can_review_and_rating_is_shown(self):
        self.client.force_login(self.customer)

        response = self.client.post(
            reverse("submit_review", args=[self.destination.slug]),
            {"rating": 5, "comment": "A wonderful trip."},
        )

        self.assertRedirects(
            response,
            reverse("destination_detail", args=[self.destination.slug]),
        )
        review = Review.objects.get()
        self.assertEqual(review.user, self.customer)
        self.assertEqual(review.destination, self.destination)
        self.assertEqual(review.rating, 5)
        detail = self.client.get(reverse("destination_detail", args=[self.destination.slug]))
        self.assertContains(detail, "5.0 / 5")
        self.assertContains(detail, "from 1 review")
        self.assertContains(detail, "A wonderful trip.")

    def test_customer_can_review_only_once_per_destination(self):
        self.client.force_login(self.customer)
        url = reverse("submit_review", args=[self.destination.slug])

        self.client.post(url, {"rating": 4, "comment": "First review."})
        duplicate_response = self.client.post(
            url,
            {"rating": 1, "comment": "Trying a second review."},
        )

        self.assertRedirects(
            duplicate_response,
            reverse("destination_detail", args=[self.destination.slug]),
        )
        self.assertEqual(Review.objects.filter(user=self.customer).count(), 1)

    def test_review_form_rejects_ratings_outside_one_to_five(self):
        self.client.force_login(self.customer)

        response = self.client.post(
            reverse("submit_review", args=[self.destination.slug]),
            {"rating": 6, "comment": "Invalid rating."},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Review.objects.count(), 0)

    def test_destination_card_shows_review_rating(self):
        Review.objects.create(
            user=self.customer,
            destination=self.destination,
            rating=4,
            comment="A nice trip.",
        )

        response = self.client.get(reverse("home"))

        self.assertContains(response, "★ 4.0")
        self.assertContains(response, "1 review")


class DestinationFilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.low_price = Destination.objects.create(
            name="Coast Escape",
            slug="coast-escape",
            country="Coastland",
            short_description="A beach escape.",
            description="Beach details.",
            price="100.00",
            duration_days=3,
            image_url="https://example.com/coast.jpg",
        )
        Destination.objects.create(
            name="Coast Retreat",
            slug="coast-retreat",
            country="Coastland",
            short_description="A coastal retreat.",
            description="Retreat details.",
            price="500.00",
            duration_days=5,
            image_url="https://example.com/retreat.jpg",
        )
        Destination.objects.create(
            name="Highland Walk",
            slug="highland-walk",
            country="Hill Republic",
            short_description="A walk in the hills.",
            description="Walking details.",
            price="150.00",
            duration_days=3,
            image_url="https://example.com/highland.jpg",
        )

    def test_search_filters_by_keyword_country_price_and_duration(self):
        response = self.client.get(
            reverse("destinations"),
            {
                "q": "Coast",
                "country": "Coastland",
                "min_price": "90",
                "max_price": "200",
                "duration": "3",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Coast Escape")
        self.assertNotContains(response, "Coast Retreat")
        self.assertNotContains(response, "Highland Walk")

    def test_filters_reject_maximum_price_below_minimum(self):
        response = self.client.get(
            reverse("destinations"),
            {"min_price": "300", "max_price": "100"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Maximum price must be greater than or equal to minimum price.",
        )

    def test_price_sort_orders_destinations(self):
        response = self.client.get(reverse("destinations"), {"sort": "price_asc"})

        self.assertEqual(response.context["destinations"][0].name, "Coast Escape")

    def test_top_rated_sort_places_reviewed_destinations_first(self):
        reviewer = User.objects.create_user(username="filter-reviewer")
        reviewed_destination = Destination.objects.get(slug="coast-retreat")
        Review.objects.create(
            user=reviewer,
            destination=reviewed_destination,
            rating=5,
            comment="Excellent.",
        )

        response = self.client.get(reverse("destinations"), {"sort": "top_rated"})

        self.assertEqual(response.context["destinations"][0], reviewed_destination)

    def test_newest_sort_uses_destination_creation_time(self):
        Destination.objects.filter(pk=self.low_price.pk).update(
            created_at=timezone.now() - timedelta(days=2)
        )
        newest = Destination.objects.create(
            name="New Coast",
            slug="new-coast",
            country="Coastland",
            short_description="A new destination.",
            description="New destination details.",
            price="250.00",
            duration_days=4,
            image_url="https://example.com/new-coast.jpg",
        )

        response = self.client.get(reverse("destinations"), {"sort": "newest"})

        self.assertEqual(response.context["destinations"][0], newest)

    def test_pagination_keeps_active_filters_in_next_link(self):
        for number in range(10):
            Destination.objects.create(
                name=f"Paged Escape {number}",
                slug=f"paged-escape-{number}",
                country="Pageland",
                short_description="A paginated destination.",
                description="Pagination test details.",
                price=Decimal("100.00") + number,
                duration_days=3,
                image_url=f"https://example.com/paged-{number}.jpg",
            )

        response = self.client.get(
            reverse("destinations"),
            {"country": "Pageland", "sort": "newest"},
        )

        self.assertEqual(len(response.context["destinations"]), 9)
        self.assertContains(response, "?country=Pageland&amp;sort=newest&amp;page=2")

    def test_non_numeric_page_number_returns_first_page(self):
        for number in range(10):
            Destination.objects.create(
                name=f"Page Test {number}",
                slug=f"page-test-{number}",
                country="Pageland",
                short_description="A paginated destination.",
                description="Pagination test details.",
                price="100.00",
                duration_days=3,
                image_url=f"https://example.com/page-test-{number}.jpg",
            )

        response = self.client.get(reverse("destinations"), {"page": "not-a-page"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 1)


class DestinationImageTests(TestCase):
    def test_detail_prefers_uploaded_image_and_media_settings_are_configured(self):
        destination = Destination.objects.create(
            name="Image Bay",
            slug="image-bay",
            country="Example",
            short_description="An uploaded destination image.",
            description="Image details.",
            price="120.00",
            duration_days=2,
            image_url="https://example.com/fallback.jpg",
        )
        image_buffer = BytesIO()
        Image.new("RGB", (1, 1), color="blue").save(image_buffer, format="PNG")

        with TemporaryDirectory() as media_directory:
            with override_settings(MEDIA_ROOT=media_directory):
                destination.image.save(
                    "uploaded.png",
                    ContentFile(image_buffer.getvalue()),
                    save=True,
                )
                response = self.client.get(
                    reverse("destination_detail", args=[destination.slug])
                )

        self.assertContains(response, "/media/destinations/uploaded.png")
        self.assertNotContains(response, "https://example.com/fallback.jpg")
        self.assertEqual(settings.MEDIA_URL, "/media/")
        self.assertTrue(settings.MEDIA_ROOT)


class TravelAPIWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.destination = Destination.objects.create(
            name="API Coast",
            slug="api-coast",
            country="Example",
            short_description="An API destination.",
            description="API destination details.",
            price="220.00",
            duration_days=4,
            image_url="https://example.com/api-coast.jpg",
        )
        cls.staff = User.objects.create_user(
            username="api-staff",
            email="staff@example.com",
            password="Secure-pass-456!",
        )
        staff_group, _ = Group.objects.get_or_create(name="Staff")
        cls.staff.groups.add(staff_group)
        cls.customer = User.objects.create_user(
            username="api-customer",
            email="customer@example.com",
            password="Secure-pass-456!",
        )
        department = Department.objects.create(name="API Support")
        cls.employee = Employee.objects.create(
            name="API Advisor",
            email="api-advisor@example.com",
            position="Advisor",
            department=department,
        )

    def test_destinations_are_public_read_only_for_customers(self):
        client = APIClient()

        list_response = client.get("/api/destinations/")
        write_response = client.post(
            "/api/destinations/",
            {"name": "Blocked", "slug": "blocked"},
            format="json",
        )

        self.assertEqual(list_response.status_code, 200)
        destination_ids = [item["id"] for item in list_response.data["results"]]
        self.assertIn(self.destination.pk, destination_ids)
        self.assertEqual(write_response.status_code, 403)

    def test_staff_group_can_create_destination(self):
        client = APIClient()
        client.force_authenticate(self.staff)

        response = client.post(
            "/api/destinations/",
            {
                "name": "Staff Added",
                "slug": "staff-added",
                "country": "Example",
                "short_description": "Added by staff.",
                "description": "Staff managed destination.",
                "price": "300.00",
                "duration_days": 5,
                "image_url": "https://example.com/staff-added.jpg",
                "featured": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Destination.objects.filter(slug="staff-added").exists())

    def test_anyone_can_create_enquiry_but_cannot_read_enquiries(self):
        client = APIClient()

        create_response = client.post(
            "/api/enquiries/",
            {
                "name": "Public Customer",
                "email": "public@example.com",
                "message": "Please contact me.",
                "destination": self.destination.pk,
                "status": Enquiry.Status.CLOSED,
            },
            format="json",
        )
        list_response = client.get("/api/enquiries/")

        self.assertEqual(create_response.status_code, 201)
        self.assertEqual(Enquiry.objects.get().status, Enquiry.Status.NEW)
        self.assertEqual(list_response.status_code, 403)

    def test_staff_can_read_and_update_enquiry(self):
        enquiry = Enquiry.objects.create(
            name="Assign me",
            email="assign@example.com",
            message="Needs a follow-up.",
            destination=self.destination,
        )
        client = APIClient()
        client.force_authenticate(self.staff)

        list_response = client.get("/api/enquiries/")
        update_response = client.patch(
            f"/api/enquiries/{enquiry.pk}/",
            {
                "status": Enquiry.Status.CONTACTED,
                "assigned_to": self.employee.pk,
            },
            format="json",
        )

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(update_response.status_code, 200)
        enquiry.refresh_from_db()
        self.assertEqual(enquiry.status, Enquiry.Status.CONTACTED)
        self.assertEqual(enquiry.assigned_to, self.employee)

    def test_invalid_public_enquiry_returns_bad_request(self):
        response = APIClient().post(
            "/api/enquiries/",
            {"name": "No email", "email": "invalid", "message": "Bad request"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
