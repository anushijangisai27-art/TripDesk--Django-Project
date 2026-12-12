from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import Group
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from home.models import Destination, Enquiry
from .models import Department, Employee


class CompanyModelTests(TestCase):
    def test_employee_position_has_a_database_length_limit(self):
        field = Employee._meta.get_field("position")
        self.assertEqual(field.max_length, 100)


class DepartmentAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = User.objects.create_user(
            username="staff",
            password="secure-test-password",
            is_staff=True,
        )
        self.client.force_authenticate(self.staff)

    def test_invalid_department_returns_bad_request(self):
        response = self.client.post("/api/company/departments/", {"name": ""})

        self.assertEqual(response.status_code, 400)
        self.assertIn("name", response.data)

    def test_missing_department_returns_not_found(self):
        response = self.client.get("/api/company/departments/999/")

        self.assertEqual(response.status_code, 404)

    def test_department_creation_returns_created(self):
        response = self.client.post(
            "/api/company/departments/",
            {"name": "Operations", "description": "Trip planning"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Department.objects.filter(name="Operations").exists())

    def test_department_list_is_paginated(self):
        response = self.client.get("/api/company/departments/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("count", response.data)
        self.assertIn("results", response.data)


class StaffOperationsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.department = Department.objects.create(name="Trip Support")
        cls.employee = Employee.objects.create(
            name="Case Manager",
            email="case-manager@example.com",
            position="Travel Advisor",
            department=cls.department,
        )
        cls.destination = Destination.objects.create(
            name="Dashboard Coast",
            slug="dashboard-coast",
            country="Example",
            short_description="Dashboard test trip.",
            description="Dashboard details.",
            price="100.00",
            duration_days=3,
            image_url="https://example.com/dashboard.jpg",
        )
        cls.customer = User.objects.create_user(
            username="dashboard-customer",
            email="dashboard@example.com",
            password="Secure-pass-456!",
        )
        cls.staff = User.objects.create_user(
            username="dashboard-staff",
            email="dashboard-staff@example.com",
            password="Secure-pass-456!",
            is_staff=True,
        )
        cls.group_staff = User.objects.create_user(
            username="dashboard-group-staff",
            email="group-staff@example.com",
            password="Secure-pass-456!",
        )
        staff_group, _ = Group.objects.get_or_create(name="Staff")
        cls.group_staff.groups.add(staff_group)
        Booking.objects.create(
            user=cls.customer,
            destination=cls.destination,
            travel_date=timezone.localdate() + timedelta(days=14),
            number_of_people=2,
            status=Booking.Status.CONFIRMED,
            assigned_to=cls.employee,
        )
        Booking.objects.create(
            user=cls.customer,
            destination=cls.destination,
            travel_date=timezone.localdate() + timedelta(days=30),
            number_of_people=1,
        )
        Enquiry.objects.create(
            name="Assigned",
            email="assigned@example.com",
            message="Pending and assigned.",
            assigned_to=cls.employee,
        )
        Enquiry.objects.create(
            name="Unassigned",
            email="unassigned@example.com",
            message="Pending without owner.",
        )

    def test_dashboard_shows_aggregated_booking_and_enquiry_metrics(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse("staff_dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_bookings"], 2)
        self.assertEqual(response.context["bookings_this_month"], 2)
        self.assertEqual(response.context["confirmed_revenue"], Decimal("200.00"))
        self.assertEqual(response.context["top_destinations"][0].booking_count, 2)
        self.assertEqual(
            response.context["employees"][0].pending_enquiries,
            1,
        )
        self.assertEqual(response.context["unassigned_pending_enquiries"], 1)
        self.assertContains(response, "Confirmed revenue")
        self.assertContains(response, "Pending enquiries by employee")

    def test_staff_group_can_access_dashboard_and_customer_is_forbidden(self):
        self.client.force_login(self.group_staff)
        group_response = self.client.get(reverse("staff_dashboard"))
        self.assertEqual(group_response.status_code, 200)

        self.client.force_login(self.customer)
        customer_response = self.client.get(reverse("staff_dashboard"))
        self.assertEqual(customer_response.status_code, 403)

    def test_company_endpoints_allow_staff_group_and_deny_customers(self):
        client = APIClient()
        client.force_authenticate(self.group_staff)
        staff_response = client.get("/api/company/employees/")
        self.assertEqual(staff_response.status_code, 200)

        client.force_authenticate(self.customer)
        customer_response = client.get("/api/company/employees/")
        self.assertEqual(customer_response.status_code, 403)
