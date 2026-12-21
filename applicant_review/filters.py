
from applications.models import Application
from django.utils.dateparse import parse_date
from django.db.models import Q
from decimal import Decimal, InvalidOperation


def get_filtered_applications(params):

    applications = Application.objects.filter(
        status='APPLIED',
        candidate__deleted_at__isnull=True
    ).select_related(
        'job',
        'job__company',
        'candidate'
    )

    company_id = params.get('company_id')
    job_id = params.get('job_id')
    category_id = params.get('category_id')
    location_id = params.get('location_id')

    applied_from = params.get('applied_from')
    applied_to = params.get('applied_to')

    education_level = params.get('education_level')
    experience_min = params.get('experience_min')
    experience_max = params.get('experience_max')
    qualification = params.get('qualification')
    skills = params.get('skills')

    sent_status = params.get('sent_status')
    search = params.get('search')

    # Global search
    if search:
        applications = applications.filter(
            Q(full_name__icontains=search) |
            Q(email__icontains=search) |
            Q(phone__icontains=search) |
            Q(address__icontains=search) |
            Q(education_level__icontains=search) |
            Q(qualification__icontains=search) |
            Q(skills__icontains=search) |
            Q(job__title__icontains=search) |
            Q(job__company__name__icontains=search)
        )

    # Company filter
    if company_id:
        applications = applications.filter(
            job__company_id=company_id
        )

    # Job filter
    if job_id:
        applications = applications.filter(
            job_id=job_id
        )

    # Category filter
    if category_id:
        applications = applications.filter(
            job__category_id=category_id
        )

    # Location filter
    if location_id:
        applications = applications.filter(
            job__locations__id=location_id
        )

    # Applied from date
    if applied_from:
        from_date = parse_date(applied_from)

        if not from_date:
            return None, 'Invalid applied_from date. Use YYYY-MM-DD.'

        applications = applications.filter(
            applied_at__date__gte=from_date
        )

    # Applied to date
    if applied_to:
        to_date = parse_date(applied_to)

        if not to_date:
            return None, 'Invalid applied_to date. Use YYYY-MM-DD.'

        applications = applications.filter(
            applied_at__date__lte=to_date
        )

    # Validate date range
    if applied_from and applied_to:
        from_date = parse_date(applied_from)
        to_date = parse_date(applied_to)

        if from_date > to_date:
            return None, 'applied_from cannot be later than applied_to.'

    # Education level
    if education_level:
        valid_levels = [
            choice[0]
            for choice in Application._meta.get_field(
                'education_level'
            ).choices
        ]

        if education_level not in valid_levels:
            return None, 'Invalid education_level.'

        applications = applications.filter(
            education_level=education_level
        )

    # Minimum experience
    minimum_value = None

    if experience_min is not None and experience_min != '':
        try:
            minimum_value = Decimal(str(experience_min))

            if not minimum_value.is_finite() or minimum_value < 0:
                raise InvalidOperation

        except (InvalidOperation, ValueError):
            return None, 'experience_min must be a valid non-negative number.'

        applications = applications.filter(
            experience_years__gte=minimum_value
        )

    # Maximum experience
    maximum_value = None

    if experience_max is not None and experience_max != '':
        try:
            maximum_value = Decimal(str(experience_max))

            if not maximum_value.is_finite() or maximum_value < 0:
                raise InvalidOperation

        except (InvalidOperation, ValueError):
            return None, 'experience_max must be a valid non-negative number.'

        applications = applications.filter(
            experience_years__lte=maximum_value
        )

    # Compare experience values
    if (
        minimum_value is not None and
        maximum_value is not None and
        minimum_value > maximum_value
    ):
        return None, 'experience_min cannot be greater than experience_max.'

    # Qualification
    if qualification:
        applications = applications.filter(
            qualification__icontains=qualification
        )

    # Skills
    if skills:
        applications = applications.filter(
            skills__icontains=skills
        )

    # Sent status
    if sent_status == 'SENT':
        applications = applications.filter(
            sent_at__isnull=False
        )

    elif sent_status == 'NOT_SENT':
        applications = applications.filter(
            sent_at__isnull=True
        )

    elif sent_status:
        return None, 'Invalid sent_status. Use SENT or NOT_SENT.'

    applications = applications.distinct().order_by('-applied_at')

    return applications, None
