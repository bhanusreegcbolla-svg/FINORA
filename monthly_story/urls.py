from django.urls import path
from . import views

app_name = 'monthly_story'

urlpatterns = [
    path(
        'monthly-story/',
        views.monthly_story_view,
        name='monthly_story'
    ),

    path(
        'monthly-story/download-pdf/',
        views.download_monthly_story_pdf,
        name='download_monthly_story_pdf'
    ),
]