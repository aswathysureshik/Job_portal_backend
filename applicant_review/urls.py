from django.urls import path
from . import views

urlpatterns = [
    path(
        'applicants/',
        views.applicant_list,
        name='applicant_list'
    ),
    path(
        'applicants/<int:application_id>/',
        views.applicant_detail,
        name='applicant_detail'
    ),
    path(
        'applicants/<int:application_id>/resume/',
        views.applicant_resume,
        name='applicant_resume'
    ),
    path(
        'applicants/<int:application_id>/mark-sent/',
        views.mark_application_sent,
        name='mark_application_sent'
    ),
]