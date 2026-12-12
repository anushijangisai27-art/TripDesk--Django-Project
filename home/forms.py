from django import forms

from .models import Enquiry, Review


class EnquiryForm(forms.ModelForm):
    """Collect a contact enquiry and optionally link it to a destination."""

    class Meta:
        model = Enquiry
        fields = ("name", "email", "destination", "message")
        widgets = {
            "message": forms.Textarea(attrs={"rows": 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["destination"].required = False
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
        self.fields["destination"].widget.attrs["class"] = "form-select"


class DestinationFilterForm(forms.Form):
    """Validate search and filter values from the destinations query string."""

    SORT_CHOICES = (
        ("", "Recommended"),
        ("price_asc", "Price: low to high"),
        ("price_desc", "Price: high to low"),
        ("newest", "Newest"),
        ("top_rated", "Top rated"),
    )

    q = forms.CharField(required=False, label="Keyword")
    country = forms.ChoiceField(required=False, label="Country")
    min_price = forms.DecimalField(required=False, min_value=0, max_digits=8, decimal_places=2)
    max_price = forms.DecimalField(required=False, min_value=0, max_digits=8, decimal_places=2)
    duration = forms.IntegerField(required=False, min_value=1, label="Duration (days)")
    sort = forms.ChoiceField(required=False, choices=SORT_CHOICES)

    def __init__(self, *args, country_choices=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["country"].choices = [("", "All countries"), *country_choices]
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
        self.fields["country"].widget.attrs["class"] = "form-select"
        self.fields["sort"].widget.attrs["class"] = "form-select"
        self.fields["duration"].widget.attrs.update({"min": 1})

    def clean(self):
        cleaned_data = super().clean()
        minimum = cleaned_data.get("min_price")
        maximum = cleaned_data.get("max_price")
        if minimum is not None and maximum is not None and minimum > maximum:
            self.add_error(
                "max_price",
                "Maximum price must be greater than or equal to minimum price.",
            )
        return cleaned_data


class ReviewForm(forms.ModelForm):
    """Collect a rating and comment from an eligible customer."""

    class Meta:
        model = Review
        fields = ("rating", "comment")
        widgets = {
            "rating": forms.Select(
                choices=[(rating, f"{rating} / 5") for rating in range(1, 6)],
                attrs={"class": "form-select"},
            ),
            "comment": forms.Textarea(attrs={"rows": 4, "class": "form-control"}),
        }
