from rest_framework.permissions import BasePermission, SAFE_METHODS

from bookings.permissions import is_staff_user


class IsTripDeskStaff(BasePermission):
    """Allow access to Django staff and users in the Staff group."""

    def has_permission(self, request, view):
        return is_staff_user(request.user)


class ReadOnlyOrTripDeskStaff(BasePermission):
    """Allow public reads and restrict writes to staff."""

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or is_staff_user(request.user)
