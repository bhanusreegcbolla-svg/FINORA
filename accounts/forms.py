from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.contrib.auth.models import User
from django.db import transaction

from allauth.socialaccount.forms import SignupForm

from .models import UserProfile, PendingSignup, SupportRequest


class FinoraGoogleSignupForm(SignupForm):

    mobile = forms.CharField(
        label="Mobile Number",
        max_length=10,
        min_length=10,
        validators=[
            RegexValidator(
                regex=r'^[6-9]\d{9}$',
                message="Enter a valid 10-digit mobile number."
            )
        ],
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter your 10-digit mobile number',
            'autocomplete': 'tel',
            'inputmode': 'numeric',
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Require the Google email and prevent editing it.
        if 'email' in self.fields:
            self.fields['email'].required = True
            self.fields['email'].disabled = True

        # FINORA uses email as the username.
        if 'username' in self.fields:
            email = self.initial.get('email', '').strip().lower()

            self.initial['username'] = email
            self.fields['username'].initial = email
            self.fields['username'].widget = forms.HiddenInput()
            self.fields['username'].required = False
            self.fields['username'].disabled = True

    def clean(self):
        cleaned_data = super().clean()

        email = cleaned_data.get('email', '').strip().lower()

        if email:
            if User.objects.filter(email__iexact=email).exists():
                self.add_error(
                    'email',
                    "An account already exists with this email. "
                    "Please use your existing FINORA account."
                )

            if 'username' in self.fields:
                cleaned_data['username'] = email

        return cleaned_data

    def clean_mobile(self):
        mobile = self.cleaned_data['mobile']

        if UserProfile.objects.filter(mobile=mobile).exists():
            raise ValidationError(
                "This mobile number is already registered."
            )

        if PendingSignup.objects.filter(mobile=mobile).exists():
            raise ValidationError(
                "This mobile number is already used in a pending registration."
            )

        return mobile

    def save(self, request):
      with transaction.atomic():
        user = super().save(request)

        UserProfile.objects.create(
            user=user,
            mobile=self.cleaned_data['mobile'],
            mobile_verified=False
        )

      return user
class SupportRequestForm(forms.ModelForm):

    class Meta:
        model = SupportRequest
        fields = [
            'subject',
            'category',
            'description',
            'attachment',
        ]

        widgets = {
            'subject': forms.TextInput(attrs={
                'placeholder': 'Enter your issue subject',
            }),

            'category': forms.Select(),

            'description': forms.Textarea(attrs={
                'placeholder': 'Describe your issue...',
                'rows': 5,
            }),

            'attachment': forms.ClearableFileInput(attrs={
                'accept': '.jpg,.jpeg,.png',
            }),
        }

    def clean_attachment(self):
        attachment = self.cleaned_data.get('attachment')

        if attachment:
            if attachment.size > 5 * 1024 * 1024:
                raise forms.ValidationError(
                    'Screenshot must not exceed 5 MB.'
                )

            extension = attachment.name.lower().rsplit('.', 1)[-1]

            if extension not in ['jpg', 'jpeg', 'png']:
                raise forms.ValidationError(
                    'Only JPG, JPEG and PNG images are allowed.'
                )

        return attachment