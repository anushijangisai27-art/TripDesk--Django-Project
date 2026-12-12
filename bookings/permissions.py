from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def is_staff_user(user):
    """Treat Django staff, superusers, and members of the Staff group as staff."""
    return user.is_authenticated and (
        user.is_staff
        or user.is_superuser
        or user.groups.filter(name="Staff").exists()
    )


def staff_required(view_func):
    """Require authentication and deny logged-in users without staff access."""
    @wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not is_staff_user(request.user):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapped_view
