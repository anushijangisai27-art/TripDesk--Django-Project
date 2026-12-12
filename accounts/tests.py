from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient


class CustomerAuthenticationTests(TestCase):
    def test_account_page_requires_login(self):
        response = self.client.get(reverse("accounts:account"))

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('accounts:account')}",
        )

    def test_signup_creates_user_and_signs_them_in(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {
                "username": "traveler",
                "email": "traveler@example.com",
                "password1": "Safe-password-314!",
                "password2": "Safe-password-314!",
            },
        )

        self.assertRedirects(response, reverse("accounts:account"))
        user = User.objects.get(username="traveler")
        self.assertEqual(user.email, "traveler@example.com")
        self.assertTrue(user.check_password("Safe-password-314!"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_signup_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {
                "username": "traveler",
                "email": "traveler@example.com",
                "password1": "Safe-password-314!",
                "password2": "Different-password-314!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="traveler").exists())

    def test_logout_requires_post_and_ends_the_session(self):
        user = User.objects.create_user(username="traveler", password="Safe-password-314!")
        self.client.force_login(user)

        get_response = self.client.get(reverse("accounts:logout"))
        post_response = self.client.post(reverse("accounts:logout"))

        self.assertEqual(get_response.status_code, 405)
        self.assertRedirects(post_response, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)


class RegistrationAPITests(TestCase):
    def test_register_api_returns_created_and_hashes_password(self):
        response = APIClient().post(
            "/api/accounts/register/",
            {
                "username": "api-traveler",
                "email": "api@example.com",
                "password": "Safe-password-314!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        user = User.objects.get(username="api-traveler")
        self.assertTrue(user.check_password("Safe-password-314!"))

    def test_register_api_reports_invalid_input(self):
        response = APIClient().post(
            "/api/accounts/register/",
            {"username": "traveler", "password": "short"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_token_login_returns_a_token_for_valid_credentials(self):
        User.objects.create_user(
            username="token-user",
            email="token@example.com",
            password="Safe-password-314!",
        )

        response = APIClient().post(
            "/api/auth/token/",
            {"username": "token-user", "password": "Safe-password-314!"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["token"])

    def test_token_login_rejects_invalid_credentials(self):
        response = APIClient().post(
            "/api/auth/token/",
            {"username": "missing", "password": "wrong"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)


class APIDocumentationTests(TestCase):
    def test_schema_and_swagger_pages_are_available(self):
        schema_response = self.client.get("/api/schema/")
        docs_response = self.client.get("/api/docs/")

        self.assertEqual(schema_response.status_code, 200)
        self.assertIn("/api/destinations/", schema_response.data["paths"])
        self.assertIn("/api/bookings/", schema_response.data["paths"])
        self.assertEqual(docs_response.status_code, 200)
