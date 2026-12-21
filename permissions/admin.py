from django.contrib import admin
from .models import (
    Permission,
    RolePermission,
    UserPermission,
    PermissionChange
)

admin.site.register(Permission)
admin.site.register(RolePermission)
admin.site.register(UserPermission)
admin.site.register(PermissionChange)