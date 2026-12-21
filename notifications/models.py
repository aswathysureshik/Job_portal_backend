
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class EmailTemplate(models.Model):

    id = models.SmallAutoField(primary_key=True)

    code = models.CharField(max_length=40, unique=True)

    subject = models.CharField(max_length=200)

    body = models.TextField()

    contact_email = models.EmailField(max_length=190)

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'email_templates'

    def __str__(self):
        return self.code


class EmailLog(models.Model):

    EMAIL_TYPE_CHOICES = [
        ('APPLICATION_CONFIRMATION', 'Application Confirmation'),
        ('EMAIL_VERIFY', 'Email Verification'),
        ('PASSWORD_RESET', 'Password Reset'),
        ('DAILY_SUMMARY', 'Daily Summary'),
    ]

    STATUS_CHOICES = [
        ('SENT', 'Sent'),
        ('FAILED', 'Failed'),
    ]

    email_type = models.CharField(
        max_length=25,
        choices=EMAIL_TYPE_CHOICES
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    application = models.ForeignKey(
        'applications.Application',
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )

    recipient_email = models.EmailField(max_length=190)

    subject = models.CharField(max_length=1000)

    attempt_no = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(4)
        ]
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES
    )

    error_message = models.CharField(
        max_length=500,
        null=True,
        blank=True
    )

    attempted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'email_log'
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['application']),
            models.Index(fields=['attempted_at']),
        ]

    def __str__(self):
        return self.recipient_email + ' - ' + self.status
