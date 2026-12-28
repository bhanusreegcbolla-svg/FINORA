from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),

    # Google Authentication
    path('accounts/', include('allauth.urls')),

    # FINORA Accounts Application
    path('', include('accounts.urls')),

    # FINORA Transactions Application
    path('', include('transactions.urls')),
]