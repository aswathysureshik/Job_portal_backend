from rest_framework import serializers
from .models import EmailTemplate


class EmailTemplateSerializer(serializers.ModelSerializer):

    class Meta:
        model = EmailTemplate
        fields = [
            'id',
            'code',
            'subject',
            'body',
            'contact_email',
            'updated_by',
            'updated_at'
        ]

        read_only_fields = [
            'id',
            'code',
            'updated_by',
            'updated_at'
        ]

from .models import EmailLog


class EmailLogSerializer(serializers.ModelSerializer):

    class Meta:
        model = EmailLog
        fields = [
            'id',
            'email_type',
            'user',
            'application',
            'recipient_email',
            'subject',
            'attempt_no',
            'status',
            'error_message',
            'attempted_at'
        ]

        read_only_fields = fields

