from django.contrib import admin
from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'user',
        'transaction_type',
        'amount',
        'category',
        'date',
        'payment_method',
    )

    list_filter = (
        'transaction_type',
        'category',
        'payment_method',
        'date',
    )

    search_fields = (
        'description',
        'user__username',
        'category',
    )

    ordering = ('-date',)