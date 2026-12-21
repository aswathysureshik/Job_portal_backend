
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from applications.models import Application
from applicant_review.filters import get_filtered_applications
from permissions.utils import has_permission

import uuid

from django.db import transaction
from django.utils import timezone
from django.http import FileResponse

from jobs.models import Company, Job

from .models import ApplicantDataDownload, DownloadItem
from .utils import generate_applicant_zip
from .serializers import (
    ApplicantDataDownloadSerializer,
    DownloadItemSerializer
)


def get_export_applications(request):

    if not has_permission(request.user, 'DOWNLOAD_DATA'):
        return None, Response(
            {'message': 'You do not have permission to export applicants.'},
            status=403
        )

    params = dict(request.data.items())

    # Applications already sent are left out unless staff ask for them
    if params.get('selection_mode') == 'ALL_FILTERED':
        params.setdefault('sent_status', 'NOT_SENT')

    applications, error = get_filtered_applications(params)

    if error:
        return None, Response(
            {'message': error},
            status=400
        )

    return applications, None


def build_export(request, applications, company, job, selection_mode,
                 filters, repeat_of=None):

    # The ZIP only exists in memory, never on disk
    zip_buffer, missing_files = generate_applicant_zip(applications)

    export_ref = str(uuid.uuid4())

    file_name = (
        'applicants_' +
        timezone.now().strftime('%Y%m%d_%H%M%S') +
        '_' + export_ref[:8] +
        '.zip'
    )

    # Log who exported what
    with transaction.atomic():

        export_record = ApplicantDataDownload.objects.create(
            export_ref=export_ref,
            company=company,
            job=job,
            selection_mode=selection_mode,
            filters_json=filters,
            file_name=file_name,
            file_size=zip_buffer.getbuffer().nbytes,
            application_count=len(applications),
            exported_by=request.user,
            repeat_of=repeat_of
        )

        DownloadItem.objects.bulk_create([
            DownloadItem(download=export_record, application=application)
            for application in applications
        ])

    response = FileResponse(
        zip_buffer,
        as_attachment=True,
        filename=file_name,
        content_type='application/zip'
    )

    response['X-Missing-Files-Count'] = str(len(missing_files))

    return response


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def export_applicants(request):

    applications, error_response = get_export_applications(request)

    if error_response:
        return error_response

    selection_mode = request.data.get('selection_mode')
    selected_ids = request.data.get('application_ids', [])

    company_id = request.data.get('company_id')
    job_id = request.data.get('job_id')

    if selection_mode not in ['ALL_FILTERED', 'TICKED']:
        return Response(
            {'message': 'Invalid selection_mode.'},
            status=400
        )

    # Validate optional company
    company = None

    if company_id:
        try:
            company = Company.objects.get(id=company_id)

        except (Company.DoesNotExist, ValueError, TypeError):
            return Response(
                {'message': 'Invalid company_id.'},
                status=400
            )

    # Validate optional job
    job = None

    if job_id:
        try:
            job = Job.objects.select_related('company').get(id=job_id)

        except (Job.DoesNotExist, ValueError, TypeError):
            return Response(
                {'message': 'Invalid job_id.'},
                status=400
            )

        if company and job.company_id != company.id:
            return Response(
                {'message': 'The selected job does not belong to this company.'},
                status=400
            )

        if not company:
            company = job.company

    # Selected applications
    if selection_mode == 'TICKED':

        if not isinstance(selected_ids, list) or not selected_ids:
            return Response(
                {'message': 'application_ids must be a non-empty list.'},
                status=400
            )

        if not all(
            isinstance(app_id, int) and
            not isinstance(app_id, bool) and
            app_id > 0
            for app_id in selected_ids
        ):
            return Response(
                {'message': 'application_ids must contain only positive integer IDs.'},
                status=400
            )

        if len(selected_ids) != len(set(selected_ids)):
            return Response(
                {'message': 'Duplicate application IDs are not allowed.'},
                status=400
            )

        applications = applications.filter(id__in=selected_ids)

        if applications.count() != len(selected_ids):
            return Response(
                {'message': 'Some selected applications are invalid or do not match the current filters.'},
                status=400
            )

    # Apply optional company and job restrictions
    if company:
        applications = applications.filter(
            job__company=company
        )

    if job:
        applications = applications.filter(
            job=job
        )

    applications = applications.distinct()

    if not applications.exists():
        return Response(
            {'message': 'No applicants found for export.'},
            status=404
        )

    if (
        selection_mode == 'TICKED' and
        applications.count() != len(selected_ids)
    ):
        return Response(
            {'message': 'Some selected applications do not match the selected company or job.'},
            status=400
        )

    application_list = list(
        applications.prefetch_related('applicationanswer_set')
    )

    # Determine company automatically when possible
    company_ids = {
        application.job.company_id
        for application in application_list
    }

    if len(company_ids) == 1:
        company = Company.objects.get(id=next(iter(company_ids)))
    else:
        company = None

    return build_export(
        request,
        application_list,
        company=company,
        job=job,
        selection_mode=selection_mode,
        filters={
            key: value
            for key, value in request.data.items()
            if key != 'application_ids'
        }
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_history(request):

    if not has_permission(request.user, 'VIEW_APPLICANTS'):
        return Response(
            {'message': 'You do not have permission to view export history.'},
            status=403
        )

    exports = ApplicantDataDownload.objects.select_related(
        'company',
        'job',
        'exported_by',
        'sent_by',
        'repeat_of'
    ).order_by('-exported_at')

    company_id = request.query_params.get('company_id')
    job_id = request.query_params.get('job_id')

    if company_id:
        if not company_id.isdigit():
            return Response(
                {'message': 'Invalid company_id.'},
                status=400
            )

        exports = exports.filter(company_id=company_id)

    if job_id:
        if not job_id.isdigit():
            return Response(
                {'message': 'Invalid job_id.'},
                status=400
            )

        exports = exports.filter(job_id=job_id)

    serializer = ApplicantDataDownloadSerializer(
        exports,
        many=True
    )

    return Response(serializer.data, status=200)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def download_previous_export(request, export_id):

    if not has_permission(request.user, 'DOWNLOAD_DATA'):
        return Response(
            {'message': 'You do not have permission to download exports.'},
            status=403
        )

    try:
        export = ApplicantDataDownload.objects.get(id=export_id)

    except ApplicantDataDownload.DoesNotExist:
        return Response(
            {'message': 'Export not found.'},
            status=404
        )

    # The same applications as before, minus any removed since
    applications = list(
        Application.objects.filter(
            downloaditem__download=export,
            status='APPLIED',
            candidate__deleted_at__isnull=True
        ).select_related(
            'job',
            'job__company',
            'candidate'
        ).prefetch_related(
            'applicationanswer_set'
        ).order_by('-applied_at')
    )

    if not applications:
        return Response(
            {'message': 'Every application in this export has been removed.'},
            status=404
        )

    return build_export(
        request,
        applications,
        company=export.company,
        job=export.job,
        selection_mode=export.selection_mode,
        filters=export.filters_json,
        repeat_of=export
    )


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def mark_export_sent(request, export_id):

    if not has_permission(request.user, 'MARK_SENT'):
        return Response(
            {'message': 'You do not have permission to update export status.'},
            status=403
        )

    try:
        export = ApplicantDataDownload.objects.get(id=export_id)

    except ApplicantDataDownload.DoesNotExist:
        return Response(
            {'message': 'Export not found.'},
            status=404
        )

    if export.sent_at:
        return Response(
            {'message': 'This export is already marked as sent.'},
            status=400
        )

    now = timezone.now()

    with transaction.atomic():

        export.sent_at = now
        export.sent_by = request.user

        export.save(update_fields=['sent_at', 'sent_by'])

        # Mark every application in the export too
        Application.objects.filter(
            downloaditem__download=export,
            sent_at__isnull=True
        ).update(
            sent_at=now,
            sent_by=request.user,
            sent_download=export
        )

    return Response(
        {
            'message': 'Export marked as sent successfully.',
            'sent_at': export.sent_at,
            'sent_by': request.user.username
        },
        status=200
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_detail(request, export_id):

    if not has_permission(request.user, 'VIEW_APPLICANTS'):
        return Response(
            {'message': 'You do not have permission to view export details.'},
            status=403
        )

    try:
        export = ApplicantDataDownload.objects.select_related(
            'company',
            'job',
            'exported_by',
            'sent_by'
        ).get(id=export_id)

    except ApplicantDataDownload.DoesNotExist:
        return Response(
            {'message': 'Export not found.'},
            status=404
        )

    export_serializer = ApplicantDataDownloadSerializer(export)

    items = DownloadItem.objects.filter(
        download=export
    ).select_related(
        'application',
        'application__job'
    )

    item_serializer = DownloadItemSerializer(
        items,
        many=True
    )

    return Response(
        {
            'export': export_serializer.data,
            'applications': item_serializer.data
        },
        status=200
    )
