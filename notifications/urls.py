from django.urls import path
from . import views

urlpatterns = [
    path(
        'email-templates/',
        views.email_template_list,
        name='email_template_list'
    ),

    path(
        'email-templates/<str:code>/',
        views.email_template_detail,
        name='email_template_detail'
    ),
    path(
        'email-logs/',
        views.email_log_list,
        name='email_log_list'
    ),
]