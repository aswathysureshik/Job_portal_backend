
from rest_framework import serializers
from .models import Candidate
from forms.models import FormField
from .models import ApplicationAnswer
from django.urls import reverse


class ApplicantProfileSerializer(serializers.ModelSerializer):

    resume = serializers.FileField(
        write_only=True,
        required=False
    )

    class Meta:
        model = Candidate

        fields = [
            'full_name',
            'email',
            'phone',
            'address',
            'education_level',
            'qualification',
            'experience_years',
            'skills',
            'resume',
            'resume_original_name',
            'resume_size',
            'resume_updated_at'
        ]

        read_only_fields = [
            'resume_original_name',
            'resume_size',
            'resume_updated_at'
        ]

    def validate_resume(self, value):

        if value.size > 2 * 1024 * 1024:
            raise serializers.ValidationError(
                'Resume size must not exceed 2 MB.'
            )

        allowed_extensions = ['pdf', 'docx']

        extension = value.name.split('.')[-1].lower()

        if extension not in allowed_extensions:
            raise serializers.ValidationError(
                'Only PDF and DOCX resumes are allowed.'
            )

        # An extension is easy to fake, so check the signature too
        start = value.read(1024)
        value.seek(0)

        if extension == 'pdf':
            is_genuine = b'%PDF-' in start
        else:
            is_genuine = start.startswith(b'PK')

        if not is_genuine:
            raise serializers.ValidationError(
                'This file is not a real PDF or DOCX.'
            )

        return value

    def validate_experience_years(self, value):

        if value < 0:
            raise serializers.ValidationError(
                'Experience years cannot be negative.'
            )

        return value




class ApplicationFormFieldSerializer(serializers.ModelSerializer):

    class Meta:
        model = FormField

        fields = [
            'id',
            'label',
            'help_text',
            'field_type',
            'options',
            'is_required',
            'applies_to',
            'sort_order'
        ]





class ApplicationAnswerInputSerializer(serializers.Serializer):
    field_id = serializers.IntegerField()

    value = serializers.JSONField(
        required=False,
        allow_null=True
    )

class ApplicantDetailsInputSerializer(serializers.Serializer):

    full_name = serializers.CharField(
        required=True,
        allow_blank=False
    )

    email = serializers.EmailField(
        required=True
    )

    phone = serializers.CharField(
        required=True,
        allow_blank=False
    )

    address = serializers.CharField(
        required=True,
        allow_blank=False
    )

    education_level = serializers.ChoiceField(
        choices=[
            'SCHOOL',
            'HIGHER_SECONDARY',
            'CERTIFICATE',
            'DIPLOMA',
            'DEGREE',
            'POSTGRADUATE'
        ],
        required=True
    )

    qualification = serializers.CharField(
        required=True,
        allow_blank=False
    )

    experience_years = serializers.FloatField(
        required=True,
        min_value=0
    )

    skills = serializers.CharField(
        required=True,
        allow_blank=False
    )

    def validate_full_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                'Full name is required.'
            )

        return value

    def validate_phone(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                'Phone number is required.'
            )

        return value

    def validate_address(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                'Address is required.'
            )

        return value

    def validate_qualification(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                'Qualification is required.'
            )

        return value

    def validate_skills(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                'Skills are required.'
            )

        return value

    def validate_email(self, value):
        return value.strip()


class ApplicationSubmissionSerializer(serializers.Serializer):

    consent = serializers.BooleanField(required=True)

    applicant_details = ApplicantDetailsInputSerializer(
        required=True
    )

    answers = ApplicationAnswerInputSerializer(
        many=True,
        required=True
    )

    def validate_consent(self, value):
        if value is not True:
            raise serializers.ValidationError(
                'You must provide consent before applying.'
            )

        return value



from .models import Application


class MyApplicationSerializer(serializers.ModelSerializer):

    job_id = serializers.IntegerField(read_only=True)

    job_title = serializers.CharField(
        source='job.title',
        read_only=True
    )

    company_name = serializers.CharField(
        source='job.company_name_for_applicants',
        read_only=True
    )

    class Meta:
        model = Application
        fields = [
            'id',
            'job_id',
            'job_title',
            'company_name',
            'status',
            'applied_at'
        ]

class ApplicationAnswerDetailSerializer(serializers.ModelSerializer):

    field_label = serializers.CharField(
        source='form_field.label',
        read_only=True
    )

    field_type = serializers.CharField(
        source='form_field.field_type',
        read_only=True
    )

    class Meta:
        model = ApplicationAnswer
        fields = [
            'id',
            'field_label',
            'field_type',
            'value_text',
            'value_number',
            'value_date',
            'value_list',
            'file_original_name'
        ]


class StaffApplicationAnswerDetailSerializer(
    ApplicationAnswerDetailSerializer
):

    file_download_url = serializers.SerializerMethodField()

    class Meta(ApplicationAnswerDetailSerializer.Meta):
        fields = ApplicationAnswerDetailSerializer.Meta.fields + [
            'file_download_url'
        ]

    def get_file_download_url(self, obj):

        if not obj.file_path:
            return None

        return reverse(
            'application_answer_file',
            kwargs={'answer_id': obj.id}
        )


class ApplicationDetailSerializer(serializers.ModelSerializer):

    job_title = serializers.CharField(
        source='job.title',
        read_only=True
    )

    company_name = serializers.CharField(
        source='job.company.name',
        read_only=True
    )

    answers = StaffApplicationAnswerDetailSerializer(
        source='applicationanswer_set',
        many=True,
        read_only=True
    )

    class Meta:
        model = Application
        fields = [
            'id',
            'job_title',
            'company_name',
            'status',
            'applied_at',

            # Applicant details saved at application time
            'full_name',
            'email',
            'phone',
            'address',
            'education_level',
            'qualification',
            'experience_years',
            'skills',

            # Resume snapshot
            'resume_original_name',
            'resume_mime',
            'resume_size',

            # Submitted answers
            'answers'
        ]


class MyApplicationDetailSerializer(ApplicationDetailSerializer):

    # Applicants see their own application details,
    # but do not receive staff file download URLs.

    company_name = serializers.CharField(
        source='job.company_name_for_applicants',
        read_only=True
    )

    answers = ApplicationAnswerDetailSerializer(
        source='applicationanswer_set',
        many=True,
        read_only=True
    )
