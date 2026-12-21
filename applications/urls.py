from django.urls import path
from . import views

urlpatterns = [
    path('profile/',views.applicant_profile,name='applicant_profile'),
    path('profile/resume/',views.applicant_resume,name='applicant_resume'),
    path('prefill/',views.application_prefill,name='application_prefill'),
    path('jobs/<int:job_id>/form/',views.get_job_application_form,name='get_job_application_form'),
    path('jobs/<int:job_id>/apply/',views.submit_job_application,name='submit_job_application'),
    path('my-applications/',views.my_applications,name='my_applications'),
    path('my-applications/<int:application_id>/',views.application_detail,name='application_detail'),
    path('answers/<int:answer_id>/file/',views.application_answer_file,name='application_answer_file'),
]

