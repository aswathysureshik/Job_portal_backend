
from django.db import models
from django.conf import settings
from accounts.models import Role


class Permission(models.Model):

    id = models.SmallAutoField(primary_key=True)

    code = models.CharField(max_length=40, unique=True)

    description = models.CharField(
        max_length=200,
        null=True,
        blank=True
    )

    class Meta:
        db_table = 'permissions'

    def __str__(self):
        return self.code


class RolePermission(models.Model):

    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT
    )

    permission = models.ForeignKey(
        Permission,
        on_delete=models.PROTECT
    )

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    is_granted = models.BooleanField()

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['role', 'permission'],
                name='unique_role_permission'
            )
        ]
        db_table = 'role_permissions'

    def __str__(self):
        return self.role.name + " - " + self.permission.code


class UserPermission(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    permission = models.ForeignKey(
        Permission,
        on_delete=models.PROTECT
    )

    is_granted = models.BooleanField()

    set_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='permissions_set'
    )

    set_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_permissions'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'permission'],
                name='unique_user_permission'
            )
        ]

    def __str__(self):
        return self.user.username + " - " + self.permission.code


class PermissionChange(models.Model):

    SCOPE_CHOICES = [
        ('ROLE', 'Role'),
        ('USER', 'User'),
    ]

    scope = models.CharField(
        max_length=10,
        choices=SCOPE_CHOICES
    )

    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )

    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='permission_changes_received'
    )

    permission = models.ForeignKey(
        Permission,
        on_delete=models.PROTECT
    )

    old_value = models.BooleanField(null=True, blank=True)

    new_value = models.BooleanField(null=True, blank=True)

    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='permission_changes_made'
    )

    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'permission_changes'

    def __str__(self):
        return self.scope + " - " + self.permission.code
