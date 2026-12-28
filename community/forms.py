from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from .models import Item, Report, Resident

CATEGORY_CHOICES = (("Home", "Home"), ("Tools", "Tools"), ("Kitchen", "Kitchen"), ("Outdoor", "Outdoor"), ("Other", "Other"))


class JoinForm(forms.Form):
    invite_code = forms.CharField(max_length=32, label="Building invite code", widget=forms.TextInput(attrs={"autocomplete": "one-time-code", "placeholder": "e.g. GREENHOUSE10"}))
    display_name = forms.CharField(max_length=80, label="Your name", widget=forms.TextInput(attrs={"autocomplete": "name", "placeholder": "What neighbours call you"}))
    flat_number = forms.CharField(max_length=12, label="Flat number", widget=forms.TextInput(attrs={"autocomplete": "off", "placeholder": "e.g. 4B"}))

    def clean_invite_code(self):
        value = self.cleaned_data["invite_code"].strip()
        if value.casefold() != settings.BUILDING_INVITE_CODE.casefold():
            raise forms.ValidationError("That invite code doesn’t match this building. Check with a neighbour and try again.")
        return value

    def clean_flat_number(self):
        value = self.cleaned_data["flat_number"].strip().upper()
        if not value.replace("-", "").isalnum():
            raise forms.ValidationError("Use letters and numbers only for your flat number.")
        return value

    def save(self, building):
        name = self.cleaned_data["display_name"].strip()
        flat = self.cleaned_data["flat_number"]
        username = f"{building.pk}-{flat.casefold()}"
        try:
            with transaction.atomic():
                return Resident.objects.create(
                    building=building,
                    flat_number=flat,
                    username=username,
                    display_name=name,
                )
        except IntegrityError as error:
            # Never let an invite code alone authenticate as an already joined flat.
            raise ValidationError("That flat has already joined. Ask the building admin to help you get access.") from error


class ItemForm(forms.ModelForm):
    category = forms.ChoiceField(choices=CATEGORY_CHOICES)

    class Meta:
        model = Item
        fields = ("name", "category", "description")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Hand drill", "maxlength": 80}),
            "category": forms.Select(choices=CATEGORY_CHOICES),
            "description": forms.TextInput(attrs={"placeholder": "A short note (optional)", "maxlength": 180}),
        }


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ("reason", "details")
        widgets = {"details": forms.Textarea(attrs={"rows": 3, "maxlength": 500, "placeholder": "Add a little context (optional)"})}
