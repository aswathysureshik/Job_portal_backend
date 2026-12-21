from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('me/', views.get_user, name='get_user'),
    path('logout/', views.logout, name='logout'),
    path('change-password/', views.change_password, name='change_password'),
    path('create-user/',views.create_user_account,name='create_user_account'),
    path('users/', views.list_user_accounts, name='list_user_accounts'),
    path('dashboard-analytics/',views.dashboard_analytics,name='dashboard-analytics'),
    path('forgot-password/',views.forgot_password,name='forgot-password'),
    path('reset-password/',views.reset_password,name='reset-password'),
    path('verify-email/', views.verify_email, name='verify-email'),
    path('users/<int:user_id>/update/',views.update_user_account,name='update_user_account'),
    path('users/<int:user_id>/toggle-status/',views.toggle_user_status,name='toggle_user_status'),
]