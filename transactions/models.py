from django.db import models
from django.conf import settings
from django.utils import timezone


# Manager to display only active transactions
class ActiveTransactionManager(models.Manager):

    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)


class Transaction(models.Model):

    # Transaction Types
    INCOME = 'INCOME'
    EXPENSE = 'EXPENSE'

    TRANSACTION_TYPE_CHOICES = [
        (INCOME, 'Income'),
        (EXPENSE, 'Expense'),
    ]

    # Expense Categories
    EXPENSE_CATEGORIES = [
        ('Food', 'Food'),
        ('Shopping', 'Shopping'),
        ('Health', 'Health'),
        ('Bills & Payments', 'Bills & Payments'),
        ('Travel & Transport', 'Travel & Transport'),
        ('Other', 'Other'),
    ]

    # Income Categories
    INCOME_CATEGORIES = [
        ('Salary', 'Salary'),
        ('Business & Work', 'Business & Work'),
        ('Investments', 'Investments'),
        ('Other Income', 'Other Income'),
    ]

    # Payment Methods
    PAYMENT_METHOD_CHOICES = [
        ('UPI', 'UPI'),
        ('Cash', 'Cash'),
        ('Card', 'Card'),
        ('Bank Transfer', 'Bank Transfer'),
        ('Other', 'Other'),
        ('Unknown', 'Unknown'),
    ]

    # Database Fields
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='transactions'
    )

    transaction_type = models.CharField(
        max_length=10,
        choices=TRANSACTION_TYPE_CHOICES
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    category = models.CharField(
        max_length=50
    )

    description = models.TextField()

    date = models.DateField()

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='Unknown',
        blank=True
    )

    notes = models.TextField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    # Soft Delete Fields
    is_deleted = models.BooleanField(default=False)

    deleted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    # Managers
    objects = ActiveTransactionManager()

    all_objects = models.Manager()

    class Meta:
        ordering = ['-date', '-created_at']

    def soft_delete(self):
        """Move transaction to Recently Deleted."""

        self.is_deleted = True
        self.deleted_at = timezone.now()

        self.save(update_fields=[
            'is_deleted',
            'deleted_at'
        ])

    def restore(self):
        """Restore a deleted transaction."""

        self.is_deleted = False
        self.deleted_at = None

        self.save(update_fields=[
            'is_deleted',
            'deleted_at'
        ])

    def __str__(self):
        return f"{self.transaction_type} - ₹{self.amount} - {self.user}"