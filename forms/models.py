
from django.db import models
from django.conf import settings


class Form(models.Model):

    FORM_TYPE_CHOICES = [
        ('JOB', 'Job'),
        ('SAVED', 'Saved'),
    ]

    form_type = models.CharField(
        max_length=10,
        choices=FORM_TYPE_CHOICES
    )

    name = models.CharField(max_length=200)

    is_archived = models.BooleanField(default=False)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'forms'

    def __str__(self):
        return self.name


class FormField(models.Model):

    FIELD_TYPE_CHOICES = [
        ('SHORT_ANSWER', 'Short Answer'),
        ('PARAGRAPH', 'Paragraph'),
        ('NUMBER', 'Number'),
        ('MULTIPLE_CHOICE', 'Multiple Choice'),
        ('CHECKBOXES', 'Checkboxes'),
        ('DROPDOWN', 'Dropdown'),
        ('DATE', 'Date'),
        ('FILE', 'File'),
    ]

    APPLIES_TO_CHOICES = [
        ('ALL', 'All'),
        ('GUEST', 'Guest'),
        ('ACCOUNT', 'Account'),
    ]

    form = models.ForeignKey(
        Form,
        on_delete=models.PROTECT
    )

    label = models.CharField(max_length=255)

    help_text = models.CharField(
        max_length=500,
        null=True,
        blank=True
    )

    field_type = models.CharField(
        max_length=30,
        choices=FIELD_TYPE_CHOICES
    )

    options = models.JSONField(null=True, blank=True)

    is_required = models.BooleanField(default=False)

    applies_to = models.CharField(
        max_length=10,
        choices=APPLIES_TO_CHOICES,
        default='ALL'
    )

    sort_order = models.PositiveSmallIntegerField(default=0)

    is_hidden = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'form_fields'
        ordering = ['sort_order']
        indexes = [
            models.Index(fields=['form', 'sort_order'])
        ]

    def __str__(self):
        return self.label
