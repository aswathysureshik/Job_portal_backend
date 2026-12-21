from rest_framework import serializers
from applications.models import Application


class StaffApplicationListSerializer(serializers.ModelSerializer):

    applicant_name = serializers.CharField(
        source='full_name',
        read_only=True
    )

    applicant_email = serializers.EmailField(
        source='email',
        read_only=True
    )

    company_name = serializers.CharField(
        source='job.company.name',
        read_only=True
    )

    job_title = serializers.CharField(
        source='job.title',
        read_only=True
    )

    class Meta:
        model = Application

        fields = [
            'id',
            'applicant_name',
            'applicant_email',
            'company_name',
            'job_title',
            'education_level',
            'qualification',
            'experience_years',
            'skills',
            'status',
            'applied_at'
        ]

        read_only_fields = fields