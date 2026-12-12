import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Booking

logger = logging.getLogger(__name__)


@receiver(pre_save, sender=Booking)
def remember_booking_status(sender, instance, **kwargs):
    """Keep the saved status so updates can detect real status changes."""
    if instance.pk:
        instance._previous_status = (
            Booking.objects.filter(pk=instance.pk)
            .values_list("status", flat=True)
            .first()
        )
    else:
        instance._previous_status = None


@receiver(post_save, sender=Booking)
def send_booking_email(sender, instance, created, **kwargs):
    """Notify the customer when a booking is received or reaches a final status."""
    if created:
        subject = f"TripDesk booking request #{instance.pk} received"
        message = (
            f"Hello {instance.user.username},\n\n"
            f"We received your booking request for {instance.destination.name} "
            f"on {instance.travel_date}. Our team will review it shortly."
        )
    elif (
        instance._previous_status != instance.status
        and instance.status in (Booking.Status.CONFIRMED, Booking.Status.CANCELLED)
    ):
        subject = f"TripDesk booking #{instance.pk} {instance.get_status_display().lower()}"
        message = (
            f"Hello {instance.user.username},\n\n"
            f"Your booking for {instance.destination.name} on {instance.travel_date} "
            f"is now {instance.get_status_display().lower()}."
        )
    else:
        return

    recipient = instance.user.email.strip()
    if not recipient:
        logger.warning(
            "Booking notification for booking %s was not sent because the customer has no email.",
            instance.pk,
        )
        return

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [recipient],
        fail_silently=False,
    )
