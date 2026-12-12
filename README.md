# TripDesk

TripDesk is a Django travel agency management system for exploring destinations, requesting trips, handling enquiries, and managing travel operations. It includes a customer-facing Bootstrap site, staff workflows, and a REST API.

## Features

1. Customer signup, login, logout, and account page.
2. Destination booking requests with automatic total pricing and booking status.
3. Customer and staff access rules, including a `Staff` group.
4. Enquiries saved for staff follow-up and assignment.
5. Reviews restricted to customers with confirmed bookings.
6. Destination keyword search, filters, sorting, and pagination.
7. Email notifications for new, confirmed, and cancelled bookings.
8. Destination image uploads with URL fallback.
9. Staff dashboard with booking and enquiry metrics.
10. Token-authenticated REST API with Swagger documentation.

## Tech stack

- Python and Django
- Django REST Framework and token authentication
- drf-spectacular / OpenAPI
- SQLite
- Bootstrap 5
- Pillow for destination image uploads

## Setup

Run these commands in PowerShell from the project directory:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:SECRET_KEY = "replace-with-a-random-secret-key"
$env:DEBUG = "True"
$env:ALLOWED_HOSTS = "localhost,127.0.0.1"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The development email backend writes messages to the console. To use SMTP, set `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and `EMAIL_USE_SSL` in the environment. `DEFAULT_FROM_EMAIL` can also be configured. Keep credentials and production secrets out of source control.

To run the test suite:

```powershell
python manage.py test
```

Uploaded destination images are stored below `media/destinations/` and served by Django only while `DEBUG=True`. In production, serve media files through the deployment's web server or object storage.

Staff access is granted to users with Django's `is_staff` flag or membership in the Django group named `Staff`. Create the group and assign users through Django admin.

## API

Send `Authorization: Token <token>` for authenticated API requests. API list endpoints use page-number pagination with 10 results per page.

| Endpoint | Methods | Access |
| --- | --- | --- |
| `/api/auth/token/` | POST | Public; returns an authentication token |
| `/api/accounts/register/` | POST | Public |
| `/api/destinations/` and `/api/destinations/{id}/` | GET | Public |
| `/api/destinations/` and `/api/destinations/{id}/` | POST, PUT, PATCH, DELETE | Staff |
| `/api/bookings/` and `/api/bookings/{id}/` | GET, POST | Authenticated; customers are limited to their own bookings |
| `/api/bookings/{id}/` | PUT, PATCH, DELETE | Staff |
| `/api/enquiries/` | POST | Public |
| `/api/enquiries/` and `/api/enquiries/{id}/` | GET, PUT, PATCH | Staff |
| `/api/company/departments/` and `/api/company/departments/{id}/` | GET, POST, PUT, PATCH, DELETE | Staff |
| `/api/company/employees/` and `/api/company/employees/{id}/` | GET, POST, PUT, PATCH, DELETE | Staff |
| `/api/company/profiles/` and `/api/company/profiles/{id}/` | GET, POST, PUT, PATCH, DELETE | Staff |
| `/api/company/projects/` and `/api/company/projects/{id}/` | GET, POST, PUT, PATCH, DELETE | Staff |
| `/api/schema/` | GET | OpenAPI schema |
| `/api/docs/` | GET | Swagger UI |

## What I learned

- How to model related booking, employee, destination, review, and enquiry data.
- How to use Django authentication, role checks, forms, and database constraints to protect user actions.
- How to validate and test workflows, including ownership checks and status changes.
- How to build paginated Django REST Framework endpoints with token authentication and permissions.
- How to aggregate operational metrics and document an API with OpenAPI.
- How to configure environment-based settings and handle uploaded media safely.
