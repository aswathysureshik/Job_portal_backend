
from rest_framework import serializers

from .models import ApplicantDataDownload, DownloadItem


class ApplicantDataDownloadSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source='company.name',
        read_only=True,
        allow_null=True
    )

    job_title = serializers.CharField(
        source='job.title',
        read_only=True,
        allow_null=True
    )

    exported_by_username = serializers.CharField(
        source='exported_by.username',
        read_only=True,
        allow_null=True
    )

    sent_by_username = serializers.CharField(
        source='sent_by.username',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = ApplicantDataDownload
        fields = '__all__'
        read_only_fields = [
            'id',
            'exported_at',
            'exported_by',
            'file_size',
            'application_count'
        ]


class DownloadItemSerializer(serializers.ModelSerializer):

    applicant_name = serializers.CharField(
        source='application.full_name',
        read_only=True
    )

    applicant_email = serializers.EmailField(
        source='application.email',
        read_only=True
    )

    job_title = serializers.CharField(
        source='application.job.title',
        read_only=True
    )

    class Meta:
        model = DownloadItem
        fields = [
            'id',
            'application',
            'applicant_name',
            'applicant_email',
            'job_title'
        ]

        read_only_fields = fields
