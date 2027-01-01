from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),

    # Accounts
    path('', include('accounts.urls')),

    # Google Authentication - Django Allauth
    path('accounts/', include('allauth.urls')),

    # Transactions
    path('', include('transactions.urls')),

    # Monthly Money Story
    path('', include('monthly_story.urls')),

    # Financial Calendar
    path('', include('financial_calendar.urls')),
]