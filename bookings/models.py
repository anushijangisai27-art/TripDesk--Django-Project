from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from company.models import Employee
from home.models import Destination


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    destination = models.ForeignKey(
        Destination,
        on_delete=models.PROTECT,
        related_name="bookings",
    )
    travel_date = models.DateField()
    number_of_people = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(20)],
    )
    total_price = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    assigned_to = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        related_name="assigned_bookings",
        blank=True,
        null=True,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(number_of_people__gte=1) & Q(number_of_people__lte=20),
                name="booking_people_between_1_and_20",
            ),
        ]

    def save(self, *args, **kwargs):
        """Always calculate the total from the selected destination and party size."""
        self.total_price = Decimal(str(self.destination.price)) * self.number_of_people
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Booking #{self.pk} - {self.destination.name} ({self.get_status_display()})"
