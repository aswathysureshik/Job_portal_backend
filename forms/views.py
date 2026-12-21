
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .models import Form,FormField
from .serializers import FormSerializer,FormFieldSerializer
from permissions.utils import has_permission
from django.db import transaction

from jobs.models import Job
from django.db import transaction
from django.db.models import ProtectedError
from applications.models import ApplicationAnswer


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def form_list_create(request):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'You do not have permission to manage forms.'},
            status=status.HTTP_403_FORBIDDEN
        )

    if request.method == 'GET':

        forms = Form.objects.all().order_by('-created_at')

        serializer = FormSerializer(forms, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)

    if request.method == 'POST':

        serializer = FormSerializer(data=request.data)

        if serializer.is_valid():

            serializer.save(created_by=request.user)

            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )



@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def form_update(request, form_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'You do not have permission to manage forms.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        form = Form.objects.get(id=form_id)
    except Form.DoesNotExist:
        return Response(
            {'error': 'Form not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if form.is_archived:
        return Response(
            {'error': 'Archived forms cannot be updated.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    serializer = FormSerializer(
        form,
        data=request.data,
        partial=(request.method == 'PATCH')
    )

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )



@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def form_archive(request, form_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'You do not have permission to manage forms.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        form = Form.objects.get(id=form_id)
    except Form.DoesNotExist:
        return Response(
            {'error': 'Form not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if form.is_archived:
        return Response(
            {'error': 'Form is already archived.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    form.is_archived = True
    form.save(update_fields=['is_archived', 'updated_at'])

    return Response(
        {'message': 'Form archived successfully.'},
        status=status.HTTP_200_OK
    )




@api_view(['PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def form_update(request, form_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'You do not have permission to manage forms.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        form = Form.objects.get(id=form_id)
    except Form.DoesNotExist:
        return Response(
            {'error': 'Form not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    # DELETE SAVED FORM
    if request.method == 'DELETE':

        if form.form_type != 'SAVED':
            return Response(
                {'error': 'Only saved forms can be deleted here.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check whether the form is assigned to a job
        if Job.objects.filter(form=form).exists():
            return Response(
                {
                    'error': 'This form is assigned to a job and cannot be deleted.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Get all fields belonging to this form
        form_fields = FormField.objects.filter(form=form)

        field_ids = form_fields.values_list('id', flat=True)

        # Check whether any field is used in application answers
        if ApplicationAnswer.objects.filter(
            form_field_id__in=field_ids
        ).exists():
            return Response(
                {
                    'error': 'This form contains questions used in existing applications and cannot be deleted.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():

                # Delete unused fields first
                form_fields.delete()

                # Delete the saved form
                form.delete()

            return Response(
                {'message': 'Form deleted successfully.'},
                status=status.HTTP_200_OK
            )

        except ProtectedError:
            return Response(
                {
                    'error': 'This form is being used by other records and cannot be deleted.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    # UPDATE FORM
    if form.is_archived:
        return Response(
            {'error': 'Archived forms cannot be updated.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    serializer = FormSerializer(
        form,
        data=request.data,
        partial=(request.method == 'PATCH')
    )

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def form_field_list_create(request, form_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'You do not have permission to manage forms.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        form = Form.objects.get(id=form_id)
    except Form.DoesNotExist:
        return Response(
            {'error': 'Form not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    # GET: List form fields
    if request.method == 'GET':

        fields = FormField.objects.filter(
            form=form
        ).order_by('sort_order')

        serializer = FormFieldSerializer(fields, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)

    # POST: Create a form field
    if request.method == 'POST':

        if form.is_archived:
            return Response(
                {'error': 'Cannot add fields to an archived form.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = FormFieldSerializer(data=request.data)

        if serializer.is_valid():

            serializer.save(form=form)

            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )




@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def form_field_update(request, form_id, field_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'You do not have permission to manage forms.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        field = FormField.objects.get(
            id=field_id,
            form_id=form_id
        )
    except FormField.DoesNotExist:
        return Response(
            {'error': 'Form field not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if field.form.is_archived:
        return Response(
            {'error': 'Fields of archived forms cannot be updated.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Once a question has answers, its type can't change and its choices
    # can't be removed. New choices can still be added
    if field.applicationanswer_set.exists():

        new_type = request.data.get('field_type', field.field_type)
        new_options = request.data.get('options', field.options) or []

        removed = [
            option for option in field.options or []
            if option not in new_options
        ]

        if new_type != field.field_type or removed:
            return Response(
                {
                    'error': (
                        'This question already has answers, so its type '
                        "can't change and its choices can't be removed."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    serializer = FormFieldSerializer(
        field,
        data=request.data,
        partial=(request.method == 'PATCH')
    )

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )



@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def form_field_archive(request, form_id, field_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'You do not have permission to manage forms.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        field = FormField.objects.get(
            id=field_id,
            form_id=form_id
        )
    except FormField.DoesNotExist:
        return Response(
            {'error': 'Form field not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if field.form.is_archived:
        return Response(
            {'error': 'Form is already archived.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if field.is_hidden:
        return Response(
            {'error': 'Field is already hidden.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    field.is_hidden = True
    field.save(update_fields=['is_hidden', 'updated_at'])

    return Response(
        {'message': 'Form field hidden successfully.'},
        status=status.HTTP_200_OK
    )



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def saved_form_list(request):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'You do not have permission to manage forms.'},
            status=status.HTTP_403_FORBIDDEN
        )

    forms = Form.objects.filter(
        form_type='SAVED',
        is_archived=False
    ).order_by('-created_at')

    serializer = FormSerializer(forms, many=True)

    return Response(
        serializer.data,
        status=status.HTTP_200_OK
    )




@api_view(['POST'])
@permission_classes([IsAuthenticated])
def copy_saved_form_to_job(request, job_id, form_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'You do not have permission to manage forms.'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Get job
    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return Response(
            {'error': 'Job not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Get active saved form
    try:
        saved_form = Form.objects.get(
            id=form_id,
            form_type='SAVED',
            is_archived=False
        )
    except Form.DoesNotExist:
        return Response(
            {'error': 'Active saved form not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Check whether a form is actually assigned
    if job.form_id is not None:
        return Response(
            {'error': 'This job already has a form.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        with transaction.atomic():

            # Create a separate JOB form
            new_form = Form.objects.create(
                form_type='JOB',
                name=saved_form.name,
                created_by=request.user
            )

            # Copy all saved form fields
            saved_fields = FormField.objects.filter(
                form=saved_form
            ).order_by('sort_order')

            for field in saved_fields:

                FormField.objects.create(
                    form=new_form,
                    label=field.label,
                    help_text=field.help_text,
                    field_type=field.field_type,
                    options=field.options,
                    is_required=field.is_required,
                    applies_to=field.applies_to,
                    sort_order=field.sort_order,
                    is_hidden=field.is_hidden
                )

            # Attach copied form to job
            job.form = new_form
            job.save(update_fields=['form', 'updated_at'])

        return Response(
            {
                'message': 'Application form assigned successfully.',
                'form': FormSerializer(new_form).data,
                'fields': FormFieldSerializer(
                    FormField.objects.filter(
                        form=new_form
                    ).order_by('sort_order'),
                    many=True
                ).data
            },
            status=status.HTTP_201_CREATED
        )

    except Exception as error:
        return Response(
            {
                'error': f'Unable to assign application form: {str(error)}'
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )




@api_view(['GET'])
@permission_classes([IsAuthenticated])
def job_form_detail(request, job_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'You do not have permission to manage forms.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        job = Job.objects.select_related('form').get(id=job_id)
    except Job.DoesNotExist:
        return Response(
            {'error': 'Job not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if not job.form:
        return Response(
            {'message': 'No form is attached to this job.'},
            status=status.HTTP_404_NOT_FOUND
        )

    form = job.form

    fields = FormField.objects.filter(
        form=form
    ).order_by('sort_order')

    return Response(
        {
            'form': FormSerializer(form).data,
            'fields': FormFieldSerializer(fields, many=True).data
        },
        status=status.HTTP_200_OK
    )



@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def remove_job_form(request, job_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'You do not have permission to manage forms.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return Response(
            {'error': 'Job not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if not job.form:
        return Response(
            {'error': 'This job does not have an attached form.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Applicants have already answered this form
    if job.application_set.exists():
        return Response(
            {'error': "This job has applications, so its form can't be removed."},
            status=status.HTTP_400_BAD_REQUEST
        )

    job.form = None
    job.save(update_fields=['form', 'updated_at'])

    return Response(
        {'message': 'Form removed from job successfully.'},
        status=status.HTTP_200_OK
    )
