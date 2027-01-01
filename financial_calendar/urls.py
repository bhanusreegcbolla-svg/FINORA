from django.urls import path
from . import views

app_name = 'financial_calendar'

urlpatterns = [

    path(
        'financial-calendar/',
        views.financial_calendar_view,
        name='financial_calendar'
    ),

    path(
        'financial-calendar/upload-document/',
        views.upload_financial_document,
        name='upload_financial_document'
    ),

    path(
        'financial-calendar/save-extracted-events/',
        views.save_extracted_events,
        name='save_extracted_events'
    ),

]