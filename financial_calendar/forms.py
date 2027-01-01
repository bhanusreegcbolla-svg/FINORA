from django import forms
from .models import FinancialEvent


class FinancialEventForm(forms.ModelForm):

    class Meta:
        model = FinancialEvent

        fields = [
            'title',
            'event_type',
            'amount',
            'category',
            'due_date',
            'notes',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Electricity Bill'
            }),

            'event_type': forms.Select(attrs={
                'class': 'form-control'
            }),

            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter amount',
                'step': '0.01',
                'min': '0'
            }),

            'category': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Bills & Payments'
            }),

            'due_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Additional details (optional)',
                'rows': 3
            }),
        }

    def clean(self):
        cleaned_data = super().clean()

        event_type = cleaned_data.get('event_type')
        amount = cleaned_data.get('amount')

        if event_type in ['INCOME', 'EXPENSE'] and amount is None:
            self.add_error('amount', 'Please enter the amount.')

        if amount is not None and amount <= 0:
            self.add_error('amount', 'Amount must be greater than zero.')

        return cleaned_data
class DocumentUploadForm(forms.Form):

    document = forms.FileField(
        label="Upload Financial Document",
        help_text="Supported formats: PDF, DOCX, XLSX, PNG, JPG and JPEG."
    )

    def clean_document(self):

        document = self.cleaned_data.get('document')

        allowed_extensions = [
            '.pdf',
            '.docx',
            '.xlsx',
            '.png',
            '.jpg',
            '.jpeg',
        ]

        import os

        extension = os.path.splitext(document.name)[1].lower()

        if extension not in allowed_extensions:
            raise forms.ValidationError(
                "Unsupported file format. Please upload PDF, DOCX, XLSX or an image."
            )

        # Maximum upload size: 10 MB

        if document.size > 10 * 1024 * 1024:
            raise forms.ValidationError(
                "File size must not exceed 10 MB."
            )

        if document.size == 0:
            raise forms.ValidationError(
                "The uploaded file is empty."
            )

        return document