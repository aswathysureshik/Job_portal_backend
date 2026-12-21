from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status, serializers
from rest_framework.permissions import IsAuthenticated

import secrets
import hashlib

from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from django.core.mail import send_mail
from django.contrib.auth.models import User
from django.db.models import Count
from django.db.models.functions import TruncMonth

from .models import UserProfile, Role, UserToken

from .serializers import (
    ApplicantRegisterSerializer,
    LoginSerializer,
    LogoutSerializer,
    ChangePasswordSerializer,
    UserAccountCreateSerializer,
    UserAccountUpdateSerializer,
    ResetPasswordSerializer,
    ForgotPasswordSerializer
)

from permissions.utils import has_permission

from jobs.models import Job, Company
from applications.models import Candidate, Application


def send_verification_email(user, profile):

    # Generate a secure random token
    raw_token = secrets.token_urlsafe(32)

    # Store only the hashed token
    token_hash = hashlib.sha256(
        raw_token.encode()
    ).hexdigest()

    now = timezone.now()

    # Invalidate previous unused verification tokens
    UserToken.objects.filter(
        user=user,
        type='EMAIL_VERIFY',
        used_at__isnull=True
    ).update(used_at=now)

    UserToken.objects.create(
        user=user,
        type='EMAIL_VERIFY',
        token_hash=token_hash,
        expires_at=now + timedelta(minutes=30)
    )

    verification_link = (
        f"{settings.FRONTEND_URL.rstrip('/')}"
        f"/verify-email?token={raw_token}"
    )

    subject = "SMEC - Verify Your Email"

    message = f"""
        Hello {profile.full_name},

        Thank you for registering with SMEC.

        Please click the link below to verify your email address:

        {verification_link}

        This link expires in 30 minutes.

        Regards,
        SMEC Team
        """

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False
    )


@api_view(['POST'])
def register(request):

    serializer = ApplicantRegisterSerializer(
        data=request.data
    )

    if serializer.is_valid():

        user = serializer.save()

        profile = user.profile

        send_verification_email(user, profile)

        return Response(
            {
                'message': 'Registration successful. Please check your email to verify your account.'
            },
            status=status.HTTP_201_CREATED
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )



@api_view(['POST'])
def verify_email(request):

    raw_token = request.data.get('token')

    if not raw_token:
        return Response(
            {'message': 'Verification token is required.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Hash the received token
    token_hash = hashlib.sha256(
        raw_token.encode()
    ).hexdigest()

    now = timezone.now()

    # Find a valid verification token
    token_record = UserToken.objects.filter(
        token_hash=token_hash,
        type='EMAIL_VERIFY',
        used_at__isnull=True,
        expires_at__gt=now
    ).select_related('user').first()

    if token_record is None:
        return Response(
            {'message': 'Invalid or expired verification link.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    user = token_record.user

    if not user.is_active:
        return Response(
            {'message': 'This account is inactive.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Mark email as verified
    profile.email_verified_at = now
    profile.save(update_fields=['email_verified_at'])

    # Mark token as used
    token_record.used_at = now
    token_record.save(update_fields=['used_at'])

    # Invalidate other unused verification tokens
    UserToken.objects.filter(
        user=user,
        type='EMAIL_VERIFY',
        used_at__isnull=True
    ).update(used_at=now)

    return Response(
        {'message': 'Email verified successfully. You can now log in.'},
        status=status.HTTP_200_OK
    )


@api_view(['POST'])
def login(request):

    serializer = LoginSerializer(data=request.data)

    if serializer.is_valid():

        user = serializer.validated_data['user']
        profile = serializer.validated_data['profile']

        return Response(
            {
                'message': 'Login successful.',
                'access': serializer.validated_data['access'],
                'refresh': serializer.validated_data['refresh'],
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'full_name': profile.full_name,
                    'role': profile.role.name
                }
            },
            status=status.HTTP_200_OK
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user(request):

    user = request.user

    profile = UserProfile.objects.get(user=user)

    return Response(
        {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'full_name': profile.full_name,
            'role': profile.role.name
        },
        status=status.HTTP_200_OK
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout(request):

    serializer = LogoutSerializer(data=request.data)

    if serializer.is_valid():

        return Response(
            {'message': 'Logout successful.'},
            status=status.HTTP_200_OK
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password(request):

    serializer = ChangePasswordSerializer(
        data=request.data,
        context={'request': request}
    )

    if serializer.is_valid():

        serializer.save()

        return Response(
            {'message': 'Password changed successfully.'},
            status=status.HTTP_200_OK
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )



@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_user_account(request):

    current_role = request.user.profile.role.name

    # Only System Admin and Admin can create accounts
    if current_role not in ['SYSTEM_ADMIN', 'ADMIN']:
        return Response(
            {
                'message': 'You are not allowed to create user accounts.'
            },
            status=status.HTTP_403_FORBIDDEN
        )

    serializer = UserAccountCreateSerializer(
        data=request.data
    )

    if serializer.is_valid():

        role = Role.objects.get(
            id=serializer.validated_data['role_id']
        )

        if role.name == 'SYSTEM_ADMIN':
            return Response(
                {
                    'message': 'Creating System Admin accounts is not allowed through this API.'
                },
                status=status.HTTP_403_FORBIDDEN
            )

        permission_code = f'CREATE_{role.name}_ACCOUNT'

        if not has_permission(request.user, permission_code):
            return Response(
                {
                    'message': 'You do not have permission to create this user account.'
                },
                status=status.HTTP_403_FORBIDDEN
            )

        serializer.save()

        return Response(
            {
                'message': 'User account created successfully.'
            },
            status=status.HTTP_201_CREATED
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_user_accounts(request):

    if not has_permission(request.user, 'MANAGE_STAFF'):
        return Response(
            {
                'message': 'You do not have permission to view user accounts.'
            },
            status=status.HTTP_403_FORBIDDEN
        )

    profiles = UserProfile.objects.select_related(
        'user',
        'role'
    ).filter(
        role__name__in=['ADMIN', 'STAFF']
    ).order_by('id')

    users = []

    for profile in profiles:

        users.append({
            'id': profile.user.id,
            'full_name': profile.full_name,
            'username': profile.user.username,
            'email': profile.user.email,
            'role': profile.role.name,
            'is_active': (
                profile.deleted_at is None and profile.user.is_active
            )
        })

    return Response(
        users,
        status=status.HTTP_200_OK
    )




@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_user_account(request, user_id):

    current_role = request.user.profile.role.name

    # Check permission
    if not has_permission(request.user, 'MANAGE_STAFF'):
        return Response(
            {'message': 'You do not have permission to edit user accounts.'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Prevent editing own account through this API
    if request.user.id == user_id:
        return Response(
            {'message': 'You cannot edit your own account here.'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Find the target account
    profile = UserProfile.objects.select_related(
        'user', 'role'
    ).filter(
        user_id=user_id,
        role__name__in=['ADMIN', 'STAFF']
    ).first()

    if profile is None:
        return Response(
            {'message': 'User account not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Admin can edit Staff only
    if current_role == 'ADMIN' and profile.role.name != 'STAFF':
        return Response(
            {'message': 'You are not allowed to edit this account.'},
            status=status.HTTP_403_FORBIDDEN
        )

    serializer = UserAccountUpdateSerializer(
        profile,
        data=request.data,
        context={'user_id': user_id}
    )

    if serializer.is_valid():
        serializer.save()

        return Response(
            {'message': 'User details updated successfully.'},
            status=status.HTTP_200_OK
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )

@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def toggle_user_status(request, user_id):

    current_role = request.user.profile.role.name

    if current_role not in ['SYSTEM_ADMIN', 'ADMIN']:
        return Response(
            {'message': 'You are not allowed to change user status.'},
            status=status.HTTP_403_FORBIDDEN
        )

    if not has_permission(request.user, 'MANAGE_STAFF'):
        return Response(
            {'message': 'You do not have permission to manage users.'},
            status=status.HTTP_403_FORBIDDEN
        )

    profile = UserProfile.objects.select_related(
        'user', 'role'
    ).filter(
        user_id=user_id,
        role__name__in=['ADMIN', 'STAFF']
    ).first()

    if profile is None:
        return Response(
            {'message': 'User account not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if current_role == 'ADMIN' and profile.role.name != 'STAFF':
        return Response(
            {'message': 'You are not allowed to change this account status.'},
            status=status.HTTP_403_FORBIDDEN
        )

    if profile.deleted_at is not None:
        return Response(
            {'message': 'This account has been deleted.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    profile.user.is_active = not profile.user.is_active
    profile.user.save(update_fields=['is_active'])

    return Response(
        {
            'message': 'User status updated successfully.',
            'is_active': profile.user.is_active
        },
        status=status.HTTP_200_OK
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_analytics(request):

    user = request.user

    response_data = {}

    # Job and company statistics
    if has_permission(user, 'MANAGE_JOBS'):

        response_data['jobs'] = {
            'total': Job.objects.count(),
            'open': Job.objects.filter(status='OPEN').count(),
            'draft': Job.objects.filter(status='DRAFT').count(),
            'closed': Job.objects.filter(status='CLOSED').count(),
        }

        response_data['companies'] = {
            'total': Company.objects.count()
        }

        recent_jobs = Job.objects.select_related(
            'company'
        ).order_by('-created_at')[:5]

        response_data['recent_jobs'] = [
            {
                'id': job.id,
                'title': job.title,
                'company': job.company.name,
                'status': job.status,
                'created_at': job.created_at
            }
            for job in recent_jobs
        ]

    # Applicant and application statistics
    if has_permission(user, 'VIEW_APPLICANTS'):

        applications = Application.objects.filter(status='APPLIED')

        response_data['applicants'] = {
            'total': Candidate.objects.filter(
                deleted_at__isnull=True
            ).count()
        }

        response_data['applications'] = {
            'total': applications.count(),
            'sent': applications.filter(
                sent_at__isnull=False
            ).count(),
            'not_sent': applications.filter(
                sent_at__isnull=True
            ).count()
        }

        monthly_applications = (
            applications
            .annotate(month=TruncMonth('applied_at'))
            .values('month')
            .annotate(total=Count('id'))
            .order_by('month')
        )

        response_data['monthly_applications'] = [
            {
                'month': item['month'].strftime('%b %Y'),
                'total': item['total']
            }
            for item in monthly_applications
        ]

        recent_applications = applications.select_related(
            'job',
            'candidate'
        ).order_by('-applied_at')[:5]

        response_data['recent_applications'] = [
            {
                'id': application.id,
                'applicant': application.full_name,
                'job': application.job.title,
                'applied_at': application.applied_at,
                'sent': application.sent_at is not None
            }
            for application in recent_applications
        ]

    # User statistics
    if has_permission(user, 'MANAGE_STAFF'):

        response_data['users'] = {
            'total': UserProfile.objects.filter(
                deleted_at__isnull=True
            ).count()
        }

    return Response(response_data)




@api_view(['POST'])
def forgot_password(request):

    serializer = ForgotPasswordSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    email = serializer.validated_data['email']

    profile = UserProfile.objects.select_related(
        'user'
    ).filter(
        user__email__iexact=email,
        user__is_active=True,
        deleted_at__isnull=True
    ).first()

    # Always return the same response
    if profile is not None:

        user = profile.user

        raw_token = secrets.token_urlsafe(32)

        token_hash = hashlib.sha256(
            raw_token.encode()
        ).hexdigest()

        now = timezone.now()

        # Invalidate previous unused password reset tokens
        UserToken.objects.filter(
            user=user,
            type='PASSWORD_RESET',
            used_at__isnull=True
        ).update(used_at=now)

        UserToken.objects.create(
            user=user,
            type='PASSWORD_RESET',
            token_hash=token_hash,
            expires_at=now + timedelta(minutes=30)
        )

        reset_link = (
            f"{settings.FRONTEND_URL.rstrip('/')}"
            f"/reset-password?token={raw_token}"
        )

        subject = "SMEC - Password Reset"

        message = f"""
Hello {profile.full_name},

We received a request to reset your SMEC account password.

Click the link below to reset your password:

{reset_link}

This link will expire in 30 minutes.

If you did not request a password reset, you can ignore this email.

Regards,
SMEC Team
"""

        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False
        )

    return Response(
        {
            'message': 'If an account exists with this email, a password reset link has been sent.'
        },
        status=status.HTTP_200_OK
    )



@api_view(['POST'])
def reset_password(request):

    serializer = ResetPasswordSerializer(
        data=request.data
    )

    if serializer.is_valid():

        try:
            serializer.save()

            return Response(
                {
                    'message': 'Password reset successfully. You can now log in with your new password.'
                },
                status=status.HTTP_200_OK
            )

        except serializers.ValidationError as error:
            return Response(
                error.detail,
                status=status.HTTP_400_BAD_REQUEST
            )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )
