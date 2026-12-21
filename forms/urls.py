from django.urls import path
from . import views

urlpatterns = [
    path('', views.form_list_create, name='form-list-create'),
    path('<int:form_id>/', views.form_update, name='form-update'),

    path(
        '<int:form_id>/fields/',
        views.form_field_list_create,
        name='form-field-list-create'
    ),

    path(
        '<int:form_id>/fields/<int:field_id>/',
        views.form_field_update,
        name='form-field-update'
    ),

    path(
        '<int:form_id>/fields/<int:field_id>/archive/',
        views.form_field_archive,
        name='form-field-archive'
    ),

    path('saved/', views.saved_form_list, name='saved-form-list'),

    path(
        'jobs/<int:job_id>/copy-saved/<int:form_id>/',
        views.copy_saved_form_to_job,
        name='copy-saved-form-to-job'
    ),

    path(
        'jobs/<int:job_id>/form/',
        views.job_form_detail,
        name='job-form-detail'
    ),

    path(
        'jobs/<int:job_id>/remove-form/',
        views.remove_job_form,
        name='remove-job-form'
    ),
]