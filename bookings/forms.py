from django import forms
from django.utils import timezone

from company.models import Employee
from .models import Booking


class BookingForm(forms.ModelForm):
    """Validate customer booking details."""

    class Meta:
        model = Booking
        fields = ("travel_date", "number_of_people", "notes")
        widgets = {
            "travel_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["number_of_people"].widget.attrs.update(
            {"min": 1, "max": 20}
        )
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

    def clean_travel_date(self):
        travel_date = self.cleaned_data["travel_date"]
        if travel_date <= timezone.localdate():
            raise forms.ValidationError("Choose a travel date in the future.")
        return travel_date

    def clean_number_of_people(self):
        number_of_people = self.cleaned_data["number_of_people"]
        if not 1 <= number_of_people <= 20:
            raise forms.ValidationError("Choose between 1 and 20 people.")
        return number_of_people


class StaffBookingForm(forms.ModelForm):
    """Allow staff to update a booking's status and assigned employee."""

    class Meta:
        model = Booking
        fields = ("status", "assigned_to")
        widgets = {
            "status": forms.Select(attrs={"class": "form-select"}),
            "assigned_to": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assigned_to"].queryset = Employee.objects.select_related(
            "department"
        )
