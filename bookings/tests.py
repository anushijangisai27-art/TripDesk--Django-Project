from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from company.models import Department, Employee
from home.models import Destination
from .models import Booking


class BookingWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.destination = Destination.objects.create(
            name="Sample Bay",
            slug="sample-bay",
            country="Example",
            short_description="A quiet place by the sea.",
            description="A longer description.",
            price="125.50",
            duration_days=4,
            image_url="https://example.com/sample.jpg",
        )
        cls.customer = User.objects.create_user(
            username="customer",
            email="customer@example.com",
            password="Secure-pass-456!",
        )
        cls.other_customer = User.objects.create_user(
            username="other",
            email="other@example.com",
            password="Secure-pass-456!",
        )
        cls.staff = User.objects.create_user(
            username="staff",
            email="staff@example.com",
            password="Secure-pass-456!",
            is_staff=True,
        )
        cls.group_staff = User.objects.create_user(
            username="group-staff",
            email="group-staff@example.com",
            password="Secure-pass-456!",
        )
        staff_group, _ = Group.objects.get_or_create(name="Staff")
        cls.group_staff.groups.add(staff_group)
        department = Department.objects.create(name="Travel Operations")
        cls.employee = Employee.objects.create(
            name="Trip Coordinator",
            email="coordinator@example.com",
            position="Coordinator",
            department=department,
        )
        cls.customer_booking = Booking.objects.create(
            user=cls.customer,
            destination=cls.destination,
            travel_date=timezone.localdate() + timedelta(days=30),
            number_of_people=2,
        )
        cls.other_booking = Booking.objects.create(
            user=cls.other_customer,
            destination=cls.destination,
            travel_date=timezone.localdate() + timedelta(days=45),
            number_of_people=1,
        )

    def test_booking_total_is_calculated_from_destination_price(self):
        self.assertEqual(self.customer_booking.total_price, Decimal("251.00"))

    def test_booking_form_requires_a_future_date_and_party_size_in_range(self):
        url = reverse("bookings:create", args=[self.destination.slug])
        self.client.force_login(self.customer)

        invalid_date = self.client.post(
            url,
            {
                "travel_date": (timezone.localdate() - timedelta(days=1)).isoformat(),
                "number_of_people": 2,
            },
        )
        too_many_people = self.client.post(
            url,
            {
                "travel_date": (timezone.localdate() + timedelta(days=10)).isoformat(),
                "number_of_people": 21,
            },
        )

        self.assertEqual(invalid_date.status_code, 400)
        self.assertContains(invalid_date, "Choose a travel date in the future.", status_code=400)
        self.assertEqual(too_many_people.status_code, 400)
        self.assertContains(too_many_people, "Choose between 1 and 20 people.", status_code=400)
        self.assertEqual(Booking.objects.count(), 2)

    def test_valid_booking_is_created_for_signed_in_customer(self):
        self.client.force_login(self.customer)
        response = self.client.post(
            reverse("bookings:create", args=[self.destination.slug]),
            {
                "travel_date": (timezone.localdate() + timedelta(days=14)).isoformat(),
                "number_of_people": 3,
                "notes": "Window seats if available",
            },
        )

        self.assertRedirects(response, reverse("bookings:my_bookings"))
        booking = Booking.objects.latest("created_at")
        self.assertEqual(booking.user, self.customer)
        self.assertEqual(booking.total_price, Decimal("376.50"))
        self.assertEqual(booking.status, Booking.Status.PENDING)

    def test_booking_creation_requires_login(self):
        response = self.client.post(
            reverse("bookings:create", args=[self.destination.slug]),
            {},
        )

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('bookings:create', args=[self.destination.slug])}",
        )

    def test_customer_sees_only_own_bookings(self):
        self.client.force_login(self.customer)

        response = self.client.get(reverse("bookings:my_bookings"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f"#{self.customer_booking.pk}")
        self.assertNotContains(response, f"#{self.other_booking.pk}")

    def test_customer_cannot_cancel_another_customers_booking(self):
        self.client.force_login(self.customer)

        response = self.client.post(
            reverse("bookings:cancel", args=[self.other_booking.pk])
        )

        self.assertEqual(response.status_code, 404)
        self.other_booking.refresh_from_db()
        self.assertEqual(self.other_booking.status, Booking.Status.PENDING)

    def test_customer_can_cancel_own_pending_booking(self):
        self.client.force_login(self.customer)

        response = self.client.post(
            reverse("bookings:cancel", args=[self.customer_booking.pk])
        )

        self.assertRedirects(response, reverse("bookings:my_bookings"))
        self.customer_booking.refresh_from_db()
        self.assertEqual(self.customer_booking.status, Booking.Status.CANCELLED)

    def test_customer_cannot_cancel_confirmed_booking(self):
        booking = Booking.objects.create(
            user=self.customer,
            destination=self.destination,
            travel_date=timezone.localdate() + timedelta(days=60),
            number_of_people=1,
            status=Booking.Status.CONFIRMED,
        )
        self.client.force_login(self.customer)

        response = self.client.post(reverse("bookings:cancel", args=[booking.pk]))

        self.assertRedirects(response, reverse("bookings:my_bookings"))
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CONFIRMED)

    def test_staff_flag_and_staff_group_can_view_all_bookings(self):
        for user in (self.staff, self.group_staff):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                response = self.client.get(reverse("bookings:staff_bookings"))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, self.customer.username)
                self.assertContains(response, self.other_customer.username)

    def test_non_staff_customer_receives_forbidden_on_staff_page(self):
        self.client.force_login(self.customer)

        response = self.client.get(reverse("bookings:staff_bookings"))

        self.assertEqual(response.status_code, 403)

    def test_staff_can_assign_employee_and_change_status(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("bookings:update", args=[self.customer_booking.pk]),
            {
                "status": Booking.Status.CONFIRMED,
                "assigned_to": self.employee.pk,
            },
        )

        self.assertRedirects(response, reverse("bookings:staff_bookings"))
        self.customer_booking.refresh_from_db()
        self.assertEqual(self.customer_booking.status, Booking.Status.CONFIRMED)
        self.assertEqual(self.customer_booking.assigned_to, self.employee)

    def test_employee_assignment_is_protected_from_customers(self):
        self.client.force_login(self.customer)

        response = self.client.post(
            reverse("bookings:update", args=[self.customer_booking.pk]),
            {
                "status": Booking.Status.CONFIRMED,
                "assigned_to": self.employee.pk,
            },
        )

        self.assertEqual(response.status_code, 403)

    def test_staff_assignment_to_missing_booking_returns_not_found(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("bookings:update", args=[9999]),
            {"status": Booking.Status.CONFIRMED, "assigned_to": ""},
        )

        self.assertEqual(response.status_code, 404)


class BookingNotificationTests(TestCase):
    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_booking_creation_sends_customer_email(self):
        destination = Destination.objects.create(
            name="Mail Bay",
            slug="mail-bay",
            country="Example",
            short_description="Email test trip.",
            description="Email test details.",
            price="75.00",
            duration_days=2,
            image_url="https://example.com/mail-bay.jpg",
        )
        customer = User.objects.create_user(
            username="mail-customer",
            email="mail-customer@example.com",
            password="Secure-pass-456!",
        )

        booking = Booking.objects.create(
            user=customer,
            destination=destination,
            travel_date=timezone.localdate() + timedelta(days=12),
            number_of_people=1,
        )

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["mail-customer@example.com"])
        self.assertIn(f"#{booking.pk} received", mail.outbox[0].subject)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_status_notifications_send_only_for_confirmed_or_cancelled_changes(self):
        destination = Destination.objects.create(
            name="Status Bay",
            slug="status-bay",
            country="Example",
            short_description="Email status test.",
            description="Status test details.",
            price="95.00",
            duration_days=2,
            image_url="https://example.com/status-bay.jpg",
        )
        customer = User.objects.create_user(
            username="status-customer",
            email="status-customer@example.com",
            password="Secure-pass-456!",
        )
        booking = Booking.objects.create(
            user=customer,
            destination=destination,
            travel_date=timezone.localdate() + timedelta(days=20),
            number_of_people=1,
        )
        self.assertEqual(len(mail.outbox), 1)

        booking.notes = "No status change"
        booking.save(update_fields=["notes"])
        self.assertEqual(len(mail.outbox), 1)

        booking.status = Booking.Status.CONFIRMED
        booking.save(update_fields=["status"])
        self.assertIn("confirmed", mail.outbox[-1].subject)
        booking.save(update_fields=["status"])
        self.assertEqual(len(mail.outbox), 2)

        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status"])
        self.assertIn("cancelled", mail.outbox[-1].subject)
        self.assertEqual(len(mail.outbox), 3)


class BookingAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.destination = Destination.objects.create(
            name="API Bay",
            slug="api-bay",
            country="Example",
            short_description="An API test trip.",
            description="API test details.",
            price="130.00",
            duration_days=3,
            image_url="https://example.com/api-bay.jpg",
        )
        cls.customer = User.objects.create_user(
            username="api-customer",
            email="api-customer@example.com",
            password="Secure-pass-456!",
        )
        cls.other_customer = User.objects.create_user(
            username="api-other",
            email="api-other@example.com",
            password="Secure-pass-456!",
        )
        cls.staff = User.objects.create_user(
            username="api-staff",
            email="api-staff@example.com",
            password="Secure-pass-456!",
            is_staff=True,
        )
        cls.customer_booking = Booking.objects.create(
            user=cls.customer,
            destination=cls.destination,
            travel_date=timezone.localdate() + timedelta(days=30),
            number_of_people=2,
        )
        cls.other_booking = Booking.objects.create(
            user=cls.other_customer,
            destination=cls.destination,
            travel_date=timezone.localdate() + timedelta(days=45),
            number_of_people=1,
        )

    def test_customer_api_list_is_scoped_to_their_bookings(self):
        client = APIClient()
        client.force_authenticate(self.customer)

        response = client.get("/api/bookings/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.customer_booking.pk)

    def test_customer_cannot_retrieve_another_customers_booking(self):
        client = APIClient()
        client.force_authenticate(self.customer)

        response = client.get(f"/api/bookings/{self.other_booking.pk}/")

        self.assertEqual(response.status_code, 404)

    def test_customer_creation_ignores_attempts_to_set_staff_fields(self):
        client = APIClient()
        client.force_authenticate(self.customer)

        response = client.post(
            "/api/bookings/",
            {
                "destination": self.destination.pk,
                "travel_date": (timezone.localdate() + timedelta(days=14)).isoformat(),
                "number_of_people": 3,
                "status": Booking.Status.CONFIRMED,
                "total_price": "1.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        booking = Booking.objects.get(pk=response.data["id"])
        self.assertEqual(booking.user, self.customer)
        self.assertEqual(booking.status, Booking.Status.PENDING)
        self.assertEqual(booking.total_price, Decimal("390.00"))

    def test_customer_cannot_update_booking_status(self):
        client = APIClient()
        client.force_authenticate(self.customer)

        response = client.patch(
            f"/api/bookings/{self.customer_booking.pk}/",
            {"status": Booking.Status.CONFIRMED},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_staff_can_update_booking_status(self):
        client = APIClient()
        client.force_authenticate(self.staff)

        response = client.patch(
            f"/api/bookings/{self.customer_booking.pk}/",
            {"status": Booking.Status.CONFIRMED},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.customer_booking.refresh_from_db()
        self.assertEqual(self.customer_booking.status, Booking.Status.CONFIRMED)
