from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),

    # Accounts
    path('', include('accounts.urls')),

    # Transactions
    path('', include('transactions.urls')),

    # Monthly Money Story
    path('', include('monthly_story.urls')),
]