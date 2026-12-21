
from django.urls import path

from . import views

urlpatterns = [
    path('categories/', views.category_list_create, name='category-list-create'),
    path('categories/<int:category_id>/', views.category_update, name='category-update'),
    path('categories/<int:category_id>/toggle-status/', views.category_toggle_status, name='category-toggle-status'),
    path('industries/', views.industry_list_create, name='industry-list-create'),
    path('industries/<int:industry_id>/', views.industry_update, name='industry-update'),
    path('industries/<int:industry_id>/toggle-status/', views.industry_toggle_status, name='industry-toggle-status'),
    path('locations/', views.location_list_create, name='location-list-create'),
    path('locations/<int:location_id>/', views.location_update, name='location-update'),
    path('locations/<int:location_id>/toggle-status/', views.location_toggle_status, name='location-toggle-status'),
    path('companies/', views.company_list_create, name='company-list-create'),
    path('companies/<int:company_id>/', views.company_update, name='company-update'),
    path('companies/<int:company_id>/toggle-status/', views.company_toggle_status, name='company-toggle-status'),
    path('jobs/', views.job_list_create, name='job-list-create'),
    path('jobs/<int:job_id>/', views.job_update, name='job-update'),
    path('jobs/<int:job_id>/publish/', views.job_publish, name='job-publish'),
    path('jobs/<int:job_id>/close/', views.job_close, name='job-close'),
    path('jobs/<int:job_id>/reopen/',views.job_reopen,name='job-reopen'),
    path('public/jobs/', views.public_job_list, name='public-job-list'),
    path('public/jobs/<int:job_id>/',views.public_job_detail,name='public-job-detail'),
    path('public/categories/', views.public_category_list, name='public-category-list'),
    path('public/industries/', views.public_industry_list, name='public-industry-list'),
    path('public/locations/', views.public_location_list, name='public-location-list'),
]
