from django import forms
from decimal import Decimal
from .models import Transaction


class TransactionForm(forms.ModelForm):

    CATEGORY_CHOICES = [
        ('', 'Select Category'),
        ('Food', 'Food'),
        ('Shopping', 'Shopping'),
        ('Health', 'Health'),
        ('Bills & Payments', 'Bills & Payments'),
        ('Travel & Transport', 'Travel & Transport'),
        ('Other', 'Other'),
        ('Salary', 'Salary'),
        ('Business & Work', 'Business & Work'),
        ('Investments', 'Investments'),
        ('Other Income', 'Other Income'),
    ]

    category = forms.ChoiceField(
        choices=CATEGORY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Transaction

        fields = [
            'transaction_type',
            'amount',
            'category',
            'description',
            'date',
            'payment_method',
            'notes',
        ]

        widgets = {
            'transaction_type': forms.Select(
                attrs={'class': 'form-control'}
            ),
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter amount',
                'step': '0.01',
                'min': '0.01'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'What did you purchase or receive?',
                'rows': 2
            }),
            'date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'payment_method': forms.Select(
                attrs={'class': 'form-control'}
            ),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Additional notes (optional)',
                'rows': 2
            }),
        }

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')

        if amount is None or amount <= Decimal('0'):
            raise forms.ValidationError(
                'Amount must be greater than zero.'
            )

        return amount

    def clean(self):
        cleaned_data = super().clean()

        transaction_type = cleaned_data.get('transaction_type')
        category = cleaned_data.get('category')

        expense_categories = [
            'Food', 'Shopping', 'Health',
            'Bills & Payments', 'Travel & Transport', 'Other'
        ]

        income_categories = [
            'Salary', 'Business & Work',
            'Investments', 'Other Income'
        ]

        if transaction_type == 'EXPENSE' and category not in expense_categories:
            self.add_error('category', 'Select a valid expense category.')

        elif transaction_type == 'INCOME' and category not in income_categories:
            self.add_error('category', 'Select a valid income category.')

        return cleaned_data