from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from django.http import FileResponse
from django.core.files.storage import default_storage

from applications.models import Application
from applications.serializers import ApplicationDetailSerializer

from permissions.utils import has_permission

from .serializers import StaffApplicationListSerializer
from .filters import get_filtered_applications
from django.utils import timezone

RESUME_TYPES = {
    'pdf': 'application/pdf',
    'docx': (
        'application/vnd.openxmlformats-officedocument'
        '.wordprocessingml.document'
    ),
}


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def applicant_list(request):

    if not has_permission(request.user, 'VIEW_APPLICANTS'):
        return Response(
            {'message': 'You do not have permission to view applicants.'},
            status=403
        )

    applications, error = get_filtered_applications(
        request.query_params
    )

    if error:
        return Response(
            {'message': error},
            status=400
        )

    serializer = StaffApplicationListSerializer(
        applications,
        many=True
    )

    return Response(serializer.data, status=200)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def applicant_detail(request, application_id):

    if not has_permission(request.user, 'VIEW_APPLICANTS'):
        return Response(
            {'message': 'You do not have permission to view applicants.'},
            status=403
        )

    try:
        application = Application.objects.select_related(
            'job',
            'job__company',
            'candidate'
        ).prefetch_related(
            'applicationanswer_set'
        ).get(
            id=application_id,
            status='APPLIED',
            candidate__deleted_at__isnull=True
        )

    except Application.DoesNotExist:
        return Response(
            {'message': 'Application not found.'},
            status=404
        )

    serializer = ApplicationDetailSerializer(application)

    return Response(serializer.data, status=200)


from django.http import FileResponse
from django.core.files.storage import default_storage


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def applicant_resume(request, application_id):

    if not has_permission(request.user, 'VIEW_APPLICANTS'):
        return Response(
            {'message': 'You do not have permission to view applicant resumes.'},
            status=403
        )

    try:
        application = Application.objects.get(
            id=application_id,
            status='APPLIED',
            candidate__deleted_at__isnull=True
        )

    except Application.DoesNotExist:
        return Response(
            {'message': 'Application not found.'},
            status=404
        )

    if not application.resume_path:
        return Response(
            {'message': 'Resume not available.'},
            status=404
        )

    if not default_storage.exists(application.resume_path):
        return Response(
            {'message': 'Resume file not found.'},
            status=404
        )

    file = default_storage.open(application.resume_path, 'rb')

    file_name = application.resume_original_name or 'resume'
    extension = file_name.split('.')[-1].lower()

    # Only a PDF opens inside the browser. Anything else is downloaded
    return FileResponse(
        file,
        as_attachment=(extension != 'pdf'),
        filename=file_name,
        content_type=RESUME_TYPES.get(extension, 'application/octet-stream')
    )


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def mark_application_sent(request, application_id):

    if not has_permission(request.user, 'MARK_SENT'):
        return Response(
            {'message': 'You do not have permission to mark applications as sent.'},
            status=403
        )

    try:
        application = Application.objects.get(
            id=application_id,
            status='APPLIED',
            candidate__deleted_at__isnull=True
        )

    except Application.DoesNotExist:
        return Response(
            {'message': 'Application not found.'},
            status=404
        )

    if application.sent_at:
        return Response(
            {'message': 'Application has already been marked as sent.'},
            status=400
        )

    application.sent_at = timezone.now()
    application.sent_by = request.user
    application.save(
        update_fields=['sent_at', 'sent_by']
    )

    return Response(
        {
            'message': 'Application marked as sent successfully.',
            'application_id': application.id,
            'sent_at': application.sent_at
        },
        status=200
    )
