from django.contrib import admin
from .models import FinancialEvent


@admin.register(FinancialEvent)
class FinancialEventAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'user',
        'event_type',
        'amount',
        'due_date',
        'status',
        'created_at',
    )

    list_filter = (
        'event_type',
        'status',
        'due_date',
    )

    search_fields = (
        'title',
        'category',
        'user__username',
    )

    ordering = ('due_date',)