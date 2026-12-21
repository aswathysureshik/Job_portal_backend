
from django.db import models
from django.contrib.auth.models import User


class Role(models.Model):

    id = models.SmallAutoField(primary_key=True)

    name = models.CharField(max_length=30, unique=True)

    description = models.CharField(max_length=200, null=True, blank=True)

    class Meta:
        db_table = 'roles'

    def __str__(self):
        return self.name


class UserProfile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT
    )

    full_name = models.CharField(max_length=120)

    email_verified_at = models.DateTimeField(null=True, blank=True)

    failed_login_count = models.PositiveSmallIntegerField(default=0)

    locked_until = models.DateTimeField(null=True, blank=True)

    daily_summary = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_accounts'
    )

    deleted_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.full_name


class UserToken(models.Model):

    TOKEN_TYPE_CHOICES = [
        ('EMAIL_VERIFY', 'Email Verification'),
        ('PASSWORD_RESET', 'Password Reset'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    type = models.CharField(
        max_length=20,
        choices=TOKEN_TYPE_CHOICES
    )

    token_hash = models.CharField(
        max_length=64,
        unique=True
    )

    expires_at = models.DateTimeField()

    used_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_tokens'
        indexes = [
            models.Index(fields=['user', 'type']),
        ]

    def __str__(self):
        return self.user.username + ' - ' + self.type
