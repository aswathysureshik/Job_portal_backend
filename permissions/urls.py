
from django.urls import path
from . import views
from .views import get_my_permissions

urlpatterns = [
    path('user-permission/',views.update_user_permission,name='update_user_permission'),
    path('user-permissions/<int:user_id>/',views.get_user_permissions,name='get_user_permissions'),
    path('user-permissions/<int:user_id>/reset/',views.reset_user_permissions,name='reset_user_permissions'),
    path('role-permission/update/',views.update_role_permission,name='update_role_permission'),
    path('my-permissions/', get_my_permissions, name='my_permissions'),
]
