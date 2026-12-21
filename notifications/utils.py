from django.conf import settings
from django.core.mail import send_mail

from .models import EmailTemplate, EmailLog


def send_application_confirmation(application):

    recipient = application.email
    user = application.candidate.user

    if not recipient:
        return False

    # Get email template
    try:
        template = EmailTemplate.objects.get(
            code='APPLICATION_CONFIRMATION'
        )

    except EmailTemplate.DoesNotExist:

        EmailLog.objects.create(
            email_type='APPLICATION_CONFIRMATION',
            user=user,
            application=application,
            recipient_email=recipient,
            subject='Application Confirmation',
            attempt_no=1,
            status='FAILED',
            error_message='Application confirmation email template not found.'
        )

        return False

    subject = template.subject
    body = template.body

    # Replace placeholders
    body = body.replace(
        '{applicant_name}',
        application.full_name or ''
    )

    body = body.replace(
        '{job_title}',
        application.job.title or ''
    )

    body = body.replace(
        '{company_name}',
        application.job.company_name_for_applicants
    )

    # Mandatory contact footer
    body += (
        "\n\nDidn't apply? Contact Smec Careers: "
        + template.contact_email
    )

    # Initial attempt + 3 retries
    for attempt in range(1, 5):

        try:
            send_mail(
                subject=subject,
                message=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient],
                fail_silently=False
            )

            EmailLog.objects.create(
                email_type='APPLICATION_CONFIRMATION',
                user=user,
                application=application,
                recipient_email=recipient,
                subject=subject,
                attempt_no=attempt,
                status='SENT'
            )

            return True

        except Exception as e:

            EmailLog.objects.create(
                email_type='APPLICATION_CONFIRMATION',
                user=user,
                application=application,
                recipient_email=recipient,
                subject=subject,
                attempt_no=attempt,
                status='FAILED',
                error_message=str(e)[:500]
            )

    return False


