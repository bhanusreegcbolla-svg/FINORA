from django.db import models
from django.conf import settings


class FinancialEvent(models.Model):

    # Event Types
    INCOME = 'INCOME'
    EXPENSE = 'EXPENSE'
    REMINDER = 'REMINDER'

    EVENT_TYPE_CHOICES = [
        (INCOME, 'Expected Income'),
        (EXPENSE, 'Payment'),
        (REMINDER, 'Reminder'),
    ]

    # Event Status
    UPCOMING = 'UPCOMING'
    PAID = 'PAID'
    RECEIVED = 'RECEIVED'
    CANCELLED = 'CANCELLED'

    STATUS_CHOICES = [
        (UPCOMING, 'Upcoming'),
        (PAID, 'Paid'),
        (RECEIVED, 'Received'),
        (CANCELLED, 'Cancelled'),
    ]

    # User
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='financial_events'
    )

    # Event Information
    title = models.CharField(max_length=150)

    event_type = models.CharField(
        max_length=10,
        choices=EVENT_TYPE_CHOICES
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    category = models.CharField(
        max_length=100,
        blank=True
    )

    due_date = models.DateField()

    status = models.CharField(
        max_length=12,
        choices=STATUS_CHOICES,
        default=UPCOMING
    )

    notes = models.TextField(
        blank=True,
        null=True
    )

    # Completion Information
    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['due_date', 'created_at']

    def __str__(self):
        return f"{self.title} - {self.due_date}"

    @property
    def is_overdue(self):
        from django.utils import timezone

        return (
            self.event_type == self.EXPENSE
            and self.status == self.UPCOMING
            and self.due_date < timezone.localdate()
        )