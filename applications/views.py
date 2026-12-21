from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.core.files.storage import default_storage
from django.utils import timezone
import os
import uuid
from .serializers import ApplicantProfileSerializer,ApplicationFormFieldSerializer,ApplicationSubmissionSerializer,MyApplicationSerializer
from .serializers import MyApplicationDetailSerializer
from django.http import FileResponse
from jobs.models import Job
from django.db import transaction
from .models import Application, ApplicationAnswer, Candidate
from datetime import date
from forms.models import FormField
from notifications.utils import send_application_confirmation
from permissions.utils import has_permission




@api_view(['GET', 'PATCH'])
@permission_classes([IsAuthenticated])
def applicant_profile(request):

    import traceback

    try:
        user = request.user

        try:
            profile = user.profile
        except Exception:
            return Response(
                {'message': 'User profile not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if profile.role.name != 'APPLICANT' or profile.deleted_at is not None:
            return Response(
                {'message': 'Only active applicants can access this profile.'},
                status=status.HTTP_403_FORBIDDEN
            )

        candidate, created = Candidate.objects.get_or_create(
            user=user,
            defaults={
                'full_name': profile.full_name,
                'email': user.email
            }
        )

        if request.method == 'GET':
            serializer = ApplicantProfileSerializer(candidate)
            return Response(serializer.data, status=status.HTTP_200_OK)

        serializer = ApplicantProfileSerializer(
            candidate,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():

            resume = serializer.validated_data.pop('resume', None)

            serializer.save()

            if resume:
                extension = os.path.splitext(resume.name)[1].lower()

                file_name = (
                    f"candidate_resumes/{user.id}/"
                    f"{uuid.uuid4().hex}{extension}"
                )

                saved_path = default_storage.save(file_name, resume)

                candidate.resume_path = saved_path
                candidate.resume_original_name = resume.name
                candidate.resume_mime = resume.content_type
                candidate.resume_size = resume.size
                candidate.resume_updated_at = timezone.now()

                candidate.save()

            return Response(
                {
                    'message': 'Applicant profile updated successfully.',
                    'profile': ApplicantProfileSerializer(candidate).data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    except Exception as e:
        traceback.print_exc()

        return Response(
            {
                'message': 'Applicant profile update failed.',
                'error': str(e)
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )





@api_view(['GET'])
@permission_classes([IsAuthenticated])
def applicant_resume(request):

    user = request.user

    try:
        profile = user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if profile.role.name != 'APPLICANT' or profile.deleted_at is not None:
        return Response(
            {'message': 'Access denied.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        candidate = Candidate.objects.get(user=user)
    except Candidate.DoesNotExist:
        return Response(
            {'message': 'Applicant profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if not candidate.resume_path:
        return Response(
            {'message': 'No resume uploaded.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if not default_storage.exists(candidate.resume_path):
        return Response(
            {'message': 'Resume file not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    file = default_storage.open(candidate.resume_path, 'rb')

    return FileResponse(
        file,
        as_attachment=True,
        filename=candidate.resume_original_name
    )




@api_view(['GET'])
@permission_classes([IsAuthenticated])
def application_prefill(request):

    user = request.user

    try:
        profile = user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if profile.role.name != 'APPLICANT' or profile.deleted_at is not None:
        return Response(
            {'message': 'Only active applicants can apply for jobs.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        candidate = Candidate.objects.get(user=user)
    except Candidate.DoesNotExist:
        return Response(
            {'message': 'Please complete your applicant profile first.'},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(
        {
            'full_name': candidate.full_name,
            'email': candidate.email,
            'phone': candidate.phone,
            'address': candidate.address,
            'education_level': candidate.education_level,
            'qualification': candidate.qualification,
            'experience_years': candidate.experience_years,
            'skills': candidate.skills,
            'resume': {
                'uploaded': bool(candidate.resume_path),
                'file_name': candidate.resume_original_name,
                'file_size': candidate.resume_size,
                'resume_url': '/api/applications/profile/resume/' if candidate.resume_path else None
            }
        },
        status=status.HTTP_200_OK
    )



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_job_application_form(request, job_id):

    try:
        profile = request.user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if profile.role.name != 'APPLICANT' or profile.deleted_at is not None:
        return Response(
            {'message': 'Only active applicants can access application forms.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        job = Job.objects.visible_to_applicants().get(id=job_id)
    except Job.DoesNotExist:
        return Response(
            {'message': 'Job not found or application is closed.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if job.last_date and job.last_date < timezone.localdate():
        return Response(
            {'message': 'Application deadline has passed.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # The form is optional: a job can have no questions of its own
    if job.form and (
        job.form.is_archived or
        job.form.form_type != 'JOB'
    ):
        return Response(
            {'message': 'A valid job application form is not assigned to this job.'},
            status=status.HTTP_404_NOT_FOUND
        )

    form_fields = FormField.objects.filter(
        form=job.form,
        is_hidden=False
    ).order_by('sort_order')

    serializer = ApplicationFormFieldSerializer(
        form_fields,
        many=True
    )

    return Response(
        {
            'job_id': job.id,
            'job_title': job.title,
            'form_id': job.form_id,
            'form_name': job.form.name if job.form else None,
            'fields': serializer.data
        },
        status=status.HTTP_200_OK
    )


def validate_answer_file(uploaded_file):
    allowed_extensions = ['.pdf', '.docx', '.jpg', '.jpeg', '.png']
    max_size = 5 * 1024 * 1024  # 5 MB

    extension = os.path.splitext(uploaded_file.name)[1].lower()

    if extension not in allowed_extensions:
        return 'Only PDF, DOCX, JPG, JPEG and PNG files are allowed.'

    if uploaded_file.size > max_size:
        return 'File size must not exceed 5 MB.'

    file_start = uploaded_file.read(8)
    uploaded_file.seek(0)

    if extension == '.pdf' and not file_start.startswith(b'%PDF'):
        return 'Invalid PDF file.'

    if extension in ['.docx']:
        if not file_start.startswith(b'PK'):
            return 'Invalid DOCX file.'

    if extension in ['.jpg', '.jpeg']:
        if not file_start.startswith(b'\xff\xd8\xff'):
            return 'Invalid JPEG file.'

    if extension == '.png':
        if not file_start.startswith(b'\x89PNG\r\n\x1a\n'):
            return 'Invalid PNG file.'

    return None



@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_job_application(request, job_id):

    import json
    import traceback

    # Check applicant role
    try:
        profile = request.user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if profile.role.name != 'APPLICANT' or profile.deleted_at is not None:
        return Response(
            {'message': 'Only active applicants can apply for jobs.'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Get or create candidate profile
    candidate, created = Candidate.objects.get_or_create(
        user=request.user,
        defaults={
            'full_name': profile.full_name,
            'email': request.user.email
        }
    )

    # Get job
    try:
        job = Job.objects.visible_to_applicants().get(id=job_id)
    except Job.DoesNotExist:
        return Response(
            {'message': 'Job not found or application is closed.'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Check application deadline
    if job.last_date and job.last_date < timezone.localdate():
        return Response(
            {'message': 'Application deadline has passed.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Validate assigned form
    if job.form and (
        job.form.is_archived or job.form.form_type != 'JOB'
    ):
        return Response(
            {'message': 'No valid application form is assigned to this job.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Check duplicate application
    if Application.objects.filter(
        candidate=candidate,
        job=job,
        status='APPLIED'
    ).exists():
        return Response(
            {'message': 'You have already applied for this job.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Get uploaded resume
    resume_file = request.FILES.get('resume')

    # Validate newly uploaded resume
    if resume_file:

        extension = os.path.splitext(resume_file.name)[1].lower()

        if extension not in ['.pdf', '.docx']:
            return Response(
                {'message': 'Only PDF and DOCX resumes are allowed.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if resume_file.size > 2 * 1024 * 1024:
            return Response(
                {'message': 'Resume file size must not exceed 2 MB.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        start = resume_file.read(1024)
        resume_file.seek(0)

        if extension == '.pdf':
            is_genuine = b'%PDF-' in start
        else:
            is_genuine = start.startswith(b'PK')

        if not is_genuine:
            return Response(
                {'message': 'This file is not a real PDF or DOCX.'},
                status=status.HTTP_400_BAD_REQUEST
            )

    # Parse multipart JSON fields
    try:
        applicant_details_data = request.data.get('applicant_details')
        answers_data = request.data.get('answers')

        if isinstance(applicant_details_data, str):
            applicant_details_data = json.loads(applicant_details_data)

        if isinstance(answers_data, str):
            answers_data = json.loads(answers_data)

        submission_data = {
            'applicant_details': applicant_details_data,
            'answers': answers_data,
            'consent': request.data.get('consent')
        }

    except (TypeError, ValueError, json.JSONDecodeError):
        return Response(
            {'message': 'Invalid application data.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Validate submission data
    serializer = ApplicationSubmissionSerializer(
        data=submission_data
    )

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    applicant_details = serializer.validated_data['applicant_details']
    answers = serializer.validated_data['answers']

    # Determine which resume will be used
    if resume_file is None:

        if not candidate.resume_path:
            return Response(
                {'message': 'Please upload your resume before applying.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not default_storage.exists(candidate.resume_path):
            return Response(
                {
                    'message': (
                        'Your existing profile resume could not be found. '
                        'Please upload a new resume.'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    # Get visible form fields
    form_fields = FormField.objects.filter(
        form=job.form,
        is_hidden=False
    ).order_by('sort_order')

    fields_by_id = {
        field.id: field for field in form_fields
    }

    # Check duplicate field IDs
    submitted_field_ids = [
        answer['field_id'] for answer in answers
    ]

    if len(submitted_field_ids) != len(set(submitted_field_ids)):
        return Response(
            {'message': 'Duplicate answers are not allowed.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Check whether submitted fields belong to this form
    valid_field_ids = set(fields_by_id.keys())

    for answer in answers:
        if answer['field_id'] not in valid_field_ids:
            return Response(
                {'message': 'Invalid form field submitted.'},
                status=status.HTTP_400_BAD_REQUEST
            )

    answers_by_field_id = {
        answer['field_id']: answer for answer in answers
    }

    # Validate visible form fields
    for field in form_fields:

        answer = answers_by_field_id.get(field.id)
        answer_found = answer is not None

        submitted_value = (
            answer.get('value') if answer_found else None
        )

        # Handle FILE fields separately
        if field.field_type == 'FILE':

            uploaded_file = request.FILES.get(
                f'answer_file_{field.id}'
            )

            if field.is_required and not uploaded_file:
                return Response(
                    {'message': f'{field.label} is required.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if uploaded_file:
                file_error = validate_answer_file(uploaded_file)

                if file_error:
                    return Response(
                        {
                            'message': f'{field.label}: {file_error}'
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

            continue

        # Validate required non-file fields
        if field.is_required and (
            not answer_found
            or submitted_value is None
            or submitted_value == ''
            or submitted_value == []
        ):
            return Response(
                {'message': f'{field.label} is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Skip optional unanswered fields
        if not answer_found or submitted_value in (None, ''):
            continue

        # Validate number fields
        if field.field_type == 'NUMBER':
            try:
                float(submitted_value)
            except (ValueError, TypeError):
                return Response(
                    {
                        'message': (
                            f'{field.label} must contain a valid number.'
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Validate date fields
        if field.field_type == 'DATE':
            try:
                date.fromisoformat(str(submitted_value))
            except (ValueError, TypeError):
                return Response(
                    {
                        'message': (
                            f'{field.label} must contain a valid date.'
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Validate multiple choice and dropdown options
        if field.field_type in ['MULTIPLE_CHOICE', 'DROPDOWN']:
            if submitted_value not in (field.options or []):
                return Response(
                    {
                        'message': (
                            f'Invalid option selected for {field.label}.'
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Validate checkbox options
        if field.field_type == 'CHECKBOXES':

            if not isinstance(submitted_value, list):
                return Response(
                    {
                        'message': (
                            f'{field.label} must contain a list of options.'
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            for selected_option in submitted_value:
                if selected_option not in (field.options or []):
                    return Response(
                        {
                            'message': (
                                f'Invalid option selected for {field.label}.'
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

    # Save application, resume and answers
    saved_resume_path = None
    saved_answer_paths = []
    old_resume_path = candidate.resume_path

    try:
        with transaction.atomic():

            # Lock the applicant's row
            candidate = Candidate.objects.select_for_update().get(
                id=candidate.id
            )

            # Check duplicate application again
            if Application.objects.filter(
                candidate=candidate,
                job=job,
                status='APPLIED'
            ).exists():
                return Response(
                    {'message': 'You have already applied for this job.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Upload and replace profile resume if a new one is selected
            if resume_file:

                extension = os.path.splitext(resume_file.name)[1].lower()

                file_name = (
                    f"candidate_resumes/{request.user.id}/"
                    f"{uuid.uuid4().hex}{extension}"
                )

                saved_resume_path = default_storage.save(
                    file_name,
                    resume_file
                )

                candidate.resume_path = saved_resume_path
                candidate.resume_original_name = resume_file.name
                candidate.resume_mime = (
                    resume_file.content_type or
                    'application/octet-stream'
                )
                candidate.resume_size = resume_file.size
                candidate.resume_updated_at = timezone.now()

                candidate.save(
                    update_fields=[
                        'resume_path',
                        'resume_original_name',
                        'resume_mime',
                        'resume_size',
                        'resume_updated_at',
                        'updated_at'
                    ]
                )

            # Create application with resume snapshot
            application = Application.objects.create(
                candidate=candidate,
                job=job,

                full_name=applicant_details['full_name'],
                email=applicant_details['email'],
                phone=applicant_details['phone'],
                address=applicant_details['address'],
                education_level=applicant_details['education_level'],
                qualification=applicant_details['qualification'],
                experience_years=applicant_details['experience_years'],
                skills=applicant_details['skills'],

                resume_path=candidate.resume_path,
                resume_original_name=candidate.resume_original_name,
                resume_mime=candidate.resume_mime,
                resume_size=candidate.resume_size,

                applied_as='ACCOUNT',
                consent_at=timezone.now(),
                consent_text=(
                    'I confirm that the information provided is accurate '
                    'and I consent to the processing of my application details.'
                ),
                status='APPLIED'
            )

            # Save application answers
            for field in form_fields:

                answer = answers_by_field_id.get(field.id)
                answer_value = (
                    answer.get('value') if answer else None
                )

                answer_data = {
                    'application': application,
                    'form_field': field
                }

                # Save FILE answer
                if field.field_type == 'FILE':

                    uploaded_file = request.FILES.get(
                        f'answer_file_{field.id}'
                    )

                    if not uploaded_file:
                        continue

                    extension = os.path.splitext(
                        uploaded_file.name
                    )[1].lower()

                    file_name = (
                        f"application_answers/{application.id}/"
                        f"{field.id}_{uuid.uuid4().hex}{extension}"
                    )

                    saved_path = default_storage.save(
                        file_name,
                        uploaded_file
                    )

                    saved_answer_paths.append(saved_path)

                    ApplicationAnswer.objects.create(
                        **answer_data,
                        file_path=saved_path,
                        file_original_name=uploaded_file.name,
                        file_mime=(
                            uploaded_file.content_type or
                            'application/octet-stream'
                        ),
                        file_size=uploaded_file.size
                    )

                    continue

                # Skip unanswered optional fields
                if answer_value is None or answer_value == '':
                    continue

                if field.field_type == 'NUMBER':
                    answer_data['value_number'] = answer_value

                elif field.field_type == 'DATE':
                    answer_data['value_date'] = date.fromisoformat(
                        str(answer_value)
                    )

                elif field.field_type == 'CHECKBOXES':
                    answer_data['value_list'] = answer_value

                else:
                    answer_data['value_text'] = str(answer_value)

                ApplicationAnswer.objects.create(**answer_data)

            # Delete old profile resume only if no application uses it
            if saved_resume_path and old_resume_path:

                def delete_old_resume_if_unused(path):
                    resume_is_used = Application.objects.filter(
                        resume_path=path
                    ).exists()

                    if (
                        not resume_is_used
                        and default_storage.exists(path)
                    ):
                        default_storage.delete(path)

                transaction.on_commit(
                    lambda path=old_resume_path:
                        delete_old_resume_if_unused(path),
                    robust=True
                )

            # Send confirmation email after transaction commits
            transaction.on_commit(
                lambda: send_application_confirmation(application),
                robust=True
            )

        return Response(
            {
                'message': 'Your application has been submitted successfully.',
                'application_id': application.id
            },
            status=status.HTTP_201_CREATED
        )

    except Exception as e:

        # Remove newly uploaded files if database transaction fails
        if saved_resume_path and default_storage.exists(saved_resume_path):
            default_storage.delete(saved_resume_path)

        for path in saved_answer_paths:
            if default_storage.exists(path):
                default_storage.delete(path)

        traceback.print_exc()

        return Response(
            {
                'message': 'Something went wrong while submitting your application.',
                'error': str(e)
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_applications(request):

    # Check applicant role
    try:
        profile = request.user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if profile.role.name != 'APPLICANT' or profile.deleted_at is not None:
        return Response(
            {'message': 'Only active applicants can access this page.'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Get candidate profile
    try:
        candidate = Candidate.objects.get(user=request.user)
    except Candidate.DoesNotExist:
        return Response(
            {'message': 'Applicant profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Get applications submitted by this applicant
    applications = Application.objects.filter(
        candidate=candidate
    ).select_related(
        'job',
        'job__company'
    ).order_by('-applied_at')

    serializer = MyApplicationSerializer(
        applications,
        many=True
    )

    return Response(
        {
            'applications': serializer.data
        },
        status=status.HTTP_200_OK
    )




@api_view(['GET'])
@permission_classes([IsAuthenticated])
def application_detail(request, application_id):

    # Check applicant role
    try:
        profile = request.user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if profile.role.name != 'APPLICANT' or profile.deleted_at is not None:
        return Response(
            {'message': 'Only active applicants can view application details.'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Get candidate profile
    try:
        candidate = Candidate.objects.get(user=request.user)
    except Candidate.DoesNotExist:
        return Response(
            {'message': 'Applicant profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Get only this applicant's application
    try:
        application = Application.objects.select_related(
            'job',
            'job__company'
        ).prefetch_related(
            'applicationanswer_set',
            'applicationanswer_set__form_field'
        ).get(
            id=application_id,
            candidate=candidate
        )
    except Application.DoesNotExist:
        return Response(
            {'message': 'Application not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = MyApplicationDetailSerializer(application)

    return Response(
        serializer.data,
        status=status.HTTP_200_OK
    )



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def application_answer_file(request, answer_id):

    # Check user profile
    try:
        profile = request.user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Only staff-side roles can access application answer files
    if profile.role.name not in ['SYSTEM_ADMIN', 'ADMIN', 'STAFF']:
        return Response(
            {'message': 'You do not have permission to access this file.'},
            status=status.HTTP_403_FORBIDDEN
        )

    if profile.deleted_at is not None:
        return Response(
            {'message': 'Your account is inactive.'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Check VIEW_APPLICANTS permission
    if not has_permission(request.user, 'VIEW_APPLICANTS'):
        return Response(
            {'message': 'You do not have permission to view applications.'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Get application answer
    answer = ApplicationAnswer.objects.filter(
        id=answer_id
    ).first()

    if not answer or not answer.file_path:
        return Response(
            {'message': 'File not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Check whether the file exists in storage
    if not default_storage.exists(answer.file_path):
        return Response(
            {'message': 'File is no longer available.'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Open and return the file
    file = default_storage.open(answer.file_path, 'rb')

    filename = os.path.basename(
        answer.file_original_name or 'application_attachment'
    )

    return FileResponse(
        file,
        as_attachment=True,
        filename=filename,
        content_type=answer.file_mime or 'application/octet-stream'
    )