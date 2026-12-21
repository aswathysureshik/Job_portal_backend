
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .models import EmailTemplate, EmailLog
from .serializers import EmailTemplateSerializer, EmailLogSerializer

from permissions.utils import has_permission


@api_view(['GET', 'PATCH'])
@permission_classes([IsAuthenticated])
def email_template_detail(request, code):

    if request.method == 'GET':

        if not has_permission(request.user, 'VIEW_EMAIL_TEMPLATES'):
            return Response(
                {'message': 'You do not have permission to view email templates.'},
                status=status.HTTP_403_FORBIDDEN
            )

    elif request.method == 'PATCH':

        if not has_permission(request.user, 'MANAGE_EMAIL_TEMPLATES'):
            return Response(
                {'message': 'You do not have permission to edit email templates.'},
                status=status.HTTP_403_FORBIDDEN
            )

    try:
        template = EmailTemplate.objects.get(code=code)

    except EmailTemplate.DoesNotExist:
        return Response(
            {'message': 'Email template not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if request.method == 'GET':

        serializer = EmailTemplateSerializer(template)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    serializer = EmailTemplateSerializer(
        template,
        data=request.data,
        partial=True
    )

    if serializer.is_valid():

        serializer.save(updated_by=request.user)

        return Response(
            {
                'message': 'Email template updated successfully.',
                'template': serializer.data
            },
            status=status.HTTP_200_OK
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def email_template_list(request):

    if not has_permission(request.user, 'VIEW_EMAIL_TEMPLATES'):
        return Response(
            {'message': 'You do not have permission to view email templates.'},
            status=status.HTTP_403_FORBIDDEN
        )

    templates = EmailTemplate.objects.all().order_by('id')

    serializer = EmailTemplateSerializer(
        templates,
        many=True
    )

    return Response(
        serializer.data,
        status=status.HTTP_200_OK
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def email_log_list(request):

    if not has_permission(request.user, 'VIEW_EMAIL_LOGS'):
        return Response(
            {'message': 'You do not have permission to view email logs.'},
            status=status.HTTP_403_FORBIDDEN
        )

    logs = EmailLog.objects.all().order_by('-attempted_at')

    serializer = EmailLogSerializer(
        logs,
        many=True
    )

    return Response(
        serializer.data,
        status=status.HTTP_200_OK
    )
