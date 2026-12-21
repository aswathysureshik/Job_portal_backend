
from django.db import models
from django.conf import settings


class ApplicantDataDownload(models.Model):

    SELECTION_MODE_CHOICES = [
        ('ALL_FILTERED', 'All Filtered'),
        ('TICKED', 'Selected Applicants'),
    ]

    export_ref = models.CharField(max_length=36)

    company = models.ForeignKey(
        'jobs.Company',
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )

    job = models.ForeignKey(
        'jobs.Job',
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )

    part_no = models.PositiveSmallIntegerField(
        null=True,
        blank=True
    )

    selection_mode = models.CharField(
        max_length=20,
        choices=SELECTION_MODE_CHOICES
    )

    filters_json = models.JSONField()

    file_name = models.CharField(max_length=255)

    file_size = models.PositiveBigIntegerField()

    application_count = models.PositiveIntegerField()

    exported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='applicant_exports'
    )

    exported_at = models.DateTimeField(auto_now_add=True)

    repeat_of = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='repeated_exports'
    )

    sent_at = models.DateTimeField(null=True, blank=True)

    sent_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='exports_marked_sent'
    )

    class Meta:
        db_table = 'applicant_data_downloads'
        indexes = [
            models.Index(fields=['export_ref']),
            models.Index(fields=['company', 'exported_at']),
        ]

    def __str__(self):
        return self.file_name


class DownloadItem(models.Model):

    download = models.ForeignKey(
        ApplicantDataDownload,
        on_delete=models.CASCADE
    )

    application = models.ForeignKey(
        'applications.Application',
        on_delete=models.PROTECT
    )

    class Meta:
        db_table = 'download_items'

        constraints = [
            models.UniqueConstraint(
                fields=['download', 'application'],
                name='unique_download_application'
            )
        ]

        indexes = [
            models.Index(fields=['application']),
        ]

    def __str__(self):
        return str(self.download.id) + ' - ' + str(self.application.id)
