
from django.urls import path
from . import views

urlpatterns = [
    path(
        'export-applicants/',
        views.export_applicants,
        name='export_applicants'
    ),

    path(
        'history/',
        views.export_history,
        name='export_history'
    ),
    path(
        'download/<int:export_id>/',
        views.download_previous_export,
        name='download_previous_export'
    ),
    path(
        'mark-sent/<int:export_id>/',
        views.mark_export_sent,
        name='mark_export_sent'
    ),
    path(
        'detail/<int:export_id>/',
        views.export_detail,
        name='export_detail'
    ),
]
