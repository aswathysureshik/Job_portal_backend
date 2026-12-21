
from django.db import models
from django.conf import settings


EDUCATION_CHOICES = [
    ('SCHOOL', 'School'),
    ('HIGHER_SECONDARY', 'Higher Secondary'),
    ('CERTIFICATE', 'Certificate'),
    ('DIPLOMA', 'Diploma'),
    ('DEGREE', 'Degree'),
    ('POSTGRADUATE', 'Postgraduate'),
]


class Candidate(models.Model):

    DELETION_REASON_CHOICES = [
        ('ACCOUNT_DELETED', 'Account Deleted'),
        ('ON_REQUEST', 'On Request'),
        ('CLEAN_UP', 'Clean Up'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    full_name = models.CharField(max_length=120)
    email = models.EmailField(max_length=190, unique=True, null=True, blank=True)
    phone = models.CharField(max_length=30, null=True, blank=True)
    address = models.CharField(max_length=300, null=True, blank=True)

    education_level = models.CharField(
        max_length=20,
        choices=EDUCATION_CHOICES,
        null=True,
        blank=True
    )

    qualification = models.CharField(max_length=150, null=True, blank=True)

    experience_years = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True
    )

    skills = models.TextField(null=True, blank=True)

    resume_path = models.CharField(max_length=300, null=True, blank=True)
    resume_original_name = models.CharField(max_length=255, null=True, blank=True)
    resume_mime = models.CharField(max_length=100, null=True, blank=True)
    resume_size = models.PositiveIntegerField(null=True, blank=True)
    resume_updated_at = models.DateTimeField(null=True, blank=True)

    deleted_at = models.DateTimeField(null=True, blank=True)

    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deleted_candidates'
    )

    deletion_reason = models.CharField(
        max_length=20,
        choices=DELETION_REASON_CHOICES,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'candidates'

    def __str__(self):
        return self.full_name


class Application(models.Model):

    APPLIED_AS_CHOICES = [
        ('ACCOUNT', 'Account'),
        ('GUEST', 'Guest'),
    ]

    STATUS_CHOICES = [
        ('APPLIED', 'Applied'),
        ('REMOVED', 'Removed'),
    ]

    REMOVAL_REASON_CHOICES = [
        ('APPLICANT_ASKED', 'Applicant Asked'),
        ('NOT_THEIR_EMAIL', 'Not Their Email'),
        ('OTHER', 'Other'),
    ]

    job = models.ForeignKey(
        'jobs.Job',
        on_delete=models.PROTECT
    )

    candidate = models.ForeignKey(
        Candidate,
        on_delete=models.PROTECT
    )

    applied_as = models.CharField(
        max_length=10,
        choices=APPLIED_AS_CHOICES
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='APPLIED'
    )

    applied_at = models.DateTimeField(auto_now_add=True)

    consent_at = models.DateTimeField()
    consent_text = models.CharField(max_length=500)

    # Applicant details copied at the time of application
    full_name = models.CharField(max_length=120, null=True, blank=True)
    email = models.EmailField(max_length=190, null=True, blank=True)
    phone = models.CharField(max_length=30, null=True, blank=True)
    address = models.CharField(max_length=300, null=True, blank=True)

    education_level = models.CharField(
        max_length=20,
        choices=EDUCATION_CHOICES,
        null=True,
        blank=True
    )

    qualification = models.CharField(max_length=150, null=True, blank=True)

    experience_years = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True
    )

    skills = models.TextField(null=True, blank=True)

    # Copy of the resume submitted with this application
    resume_path = models.CharField(max_length=300, null=True, blank=True)
    resume_original_name = models.CharField(max_length=255, null=True, blank=True)
    resume_mime = models.CharField(max_length=100, null=True, blank=True)
    resume_size = models.PositiveIntegerField(null=True, blank=True)

    removed_at = models.DateTimeField(null=True, blank=True)

    removed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='removed_applications'
    )

    removal_reason = models.CharField(
        max_length=20,
        choices=REMOVAL_REASON_CHOICES,
        null=True,
        blank=True
    )

    sent_at = models.DateTimeField(null=True, blank=True)

    sent_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='applications_marked_sent'
    )

    sent_download = models.ForeignKey(
        'exports.ApplicantDataDownload',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='applications_sent'
    )

    class Meta:
        db_table = 'applications'

    def __str__(self):
        return self.full_name or str(self.id)


class ApplicationAnswer(models.Model):

    application = models.ForeignKey(
        Application,
        on_delete=models.PROTECT
    )

    form_field = models.ForeignKey(
        'forms.FormField',
        on_delete=models.PROTECT
    )

    value_text = models.TextField(null=True, blank=True)

    value_number = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True
    )

    value_date = models.DateField(null=True, blank=True)
    value_list = models.JSONField(null=True, blank=True)

    file_path = models.CharField(max_length=300, null=True, blank=True)
    file_original_name = models.CharField(max_length=255, null=True, blank=True)
    file_mime = models.CharField(max_length=100, null=True, blank=True)
    file_size = models.PositiveIntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'application_answers'

        constraints = [
            models.UniqueConstraint(
                fields=['application', 'form_field'],
                name='unique_application_form_field'
            )
        ]

        indexes = [
            models.Index(fields=['form_field', 'value_number']),
            models.Index(fields=['form_field', 'value_date']),
        ]

    def __str__(self):
        return str(self.application.id) + " - " + self.form_field.label
