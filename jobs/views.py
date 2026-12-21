from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .models import Category, Industry, Location, Company,JobLocation,Job
from .serializers import CategorySerializer,IndustrySerializer,LocationSerializer,CompanySerializer,JobSerializer,PublicJobSerializer

from permissions.utils import has_permission
from django.utils import timezone
from rest_framework.permissions import AllowAny
from django.db import models
from django.db.models import Q
from rest_framework.pagination import PageNumberPagination
from django.db import transaction


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def category_list_create(request):

    if request.method == 'GET':

        if not has_permission(request.user, 'MANAGE_JOBS'):
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )

        categories = Category.objects.all().order_by('id')

        serializer = CategorySerializer(categories, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)

    if request.method == 'POST':

        if not has_permission(request.user, 'MANAGE_CATEGORIES'):
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = CategorySerializer(data=request.data)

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
def category_update(request, category_id):

    if not has_permission(request.user, 'MANAGE_CATEGORIES'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        category = Category.objects.get(id=category_id)
    except Category.DoesNotExist:
        return Response(
            {'error': 'Category not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = CategorySerializer(
        category,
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
def category_toggle_status(request, category_id):

    if not has_permission(request.user, 'MANAGE_CATEGORIES'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        category = Category.objects.get(id=category_id)
    except Category.DoesNotExist:
        return Response(
            {'error': 'Category not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    category.is_active = not category.is_active
    category.save()

    return Response(
        {
            'message': 'Category status updated successfully',
            'is_active': category.is_active
        },
        status=status.HTTP_200_OK
    )




@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def industry_list_create(request):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    if request.method == 'GET':

        industries = Industry.objects.all().order_by('id')

        serializer = IndustrySerializer(industries, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)

    if request.method == 'POST':

        if not has_permission(request.user, 'MANAGE_CATEGORIES'):
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = IndustrySerializer(data=request.data)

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
def industry_update(request, industry_id):

    if not has_permission(request.user, 'MANAGE_CATEGORIES'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        industry = Industry.objects.get(id=industry_id)
    except Industry.DoesNotExist:
        return Response(
            {'error': 'Industry not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = IndustrySerializer(
        industry,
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
def industry_toggle_status(request, industry_id):

    if not has_permission(request.user, 'MANAGE_CATEGORIES'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        industry = Industry.objects.get(id=industry_id)
    except Industry.DoesNotExist:
        return Response(
            {'error': 'Industry not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    industry.is_active = not industry.is_active
    industry.save()

    return Response(
        {
            'message': 'Industry status updated successfully',
            'is_active': industry.is_active
        },
        status=status.HTTP_200_OK
    )



@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def location_list_create(request):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    if request.method == 'GET':

        locations = Location.objects.all().order_by('state', 'name')

        serializer = LocationSerializer(locations, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)

    if request.method == 'POST':

        serializer = LocationSerializer(data=request.data)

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
def location_update(request, location_id):

    if not has_permission(request.user, 'MANAGE_CATEGORIES'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        location = Location.objects.get(id=location_id)
    except Location.DoesNotExist:
        return Response(
            {'error': 'Location not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = LocationSerializer(
        location,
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
def location_toggle_status(request, location_id):

    if not has_permission(request.user, 'MANAGE_CATEGORIES'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        location = Location.objects.get(id=location_id)
    except Location.DoesNotExist:
        return Response(
            {'error': 'Location not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    location.is_active = not location.is_active
    location.save()

    return Response(
        {
            'message': 'Location status updated successfully',
            'is_active': location.is_active
        },
        status=status.HTTP_200_OK
    )



@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def company_list_create(request):

    if request.method == 'GET':

        if not (
            has_permission(request.user, 'MANAGE_JOBS') or
            has_permission(request.user, 'VIEW_APPLICANTS')
        ):
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )

        companies = Company.objects.all().order_by('id')

        serializer = CompanySerializer(companies, many=True)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    if request.method == 'POST':

        if not has_permission(request.user, 'MANAGE_JOBS'):
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = CompanySerializer(
            data=request.data,
            context={'request': request}
        )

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
def company_update(request, company_id):

    if not has_permission(request.user, 'MANAGE_COMPANIES'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        company = Company.objects.get(id=company_id)
    except Company.DoesNotExist:
        return Response(
            {'error': 'Company not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = CompanySerializer(
        company,
        data=request.data,
        partial=(request.method == 'PATCH'),
        context={'request': request}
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
def company_toggle_status(request, company_id):

    if not has_permission(request.user, 'MANAGE_COMPANIES'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        company = Company.objects.get(id=company_id)
    except Company.DoesNotExist:
        return Response(
            {'error': 'Company not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    company.is_active = not company.is_active
    company.save()

    return Response(
        {
            'message': 'Company status updated successfully',
            'is_active': company.is_active
        },
        status=status.HTTP_200_OK
    )



@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def job_list_create(request):

    if request.method == 'GET':

        if not (
            has_permission(request.user, 'MANAGE_JOBS') or
            has_permission(request.user, 'VIEW_APPLICANTS')
        ):
            return Response(
                {'message': 'Permission denied.'},
                status=status.HTTP_403_FORBIDDEN
            )

        jobs = Job.objects.all().order_by('-created_at')

        serializer = JobSerializer(jobs, many=True)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'message': 'Permission denied.'},
            status=status.HTTP_403_FORBIDDEN
        )

    location_ids = request.data.get('location_ids', [])

    if not isinstance(location_ids, list):
        return Response(
            {'message': 'Locations must be provided as a list.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if len(location_ids) != len(set(location_ids)):
        return Response(
            {'message': 'Duplicate locations are not allowed.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    locations = Location.objects.filter(
        id__in=location_ids,
        is_active=True
    )

    if locations.count() != len(location_ids):
        return Response(
            {'message': 'One or more selected locations are invalid or inactive.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    serializer = JobSerializer(data=request.data)

    if serializer.is_valid():

        with transaction.atomic():

            job = serializer.save(created_by=request.user)

            JobLocation.objects.bulk_create([
                JobLocation(
                    job=job,
                    location=location
                )
                for location in locations
            ])

        return Response(
            JobSerializer(job).data,
            status=status.HTTP_201_CREATED
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )



@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def job_update(request, job_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return Response(
            {'error': 'Job not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    location_ids = request.data.get('location_ids')

    if location_ids is not None:

        if not isinstance(location_ids, list):
            return Response(
                {'error': 'location_ids must be a list'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if len(location_ids) != len(set(location_ids)):
            return Response(
                {'error': 'Duplicate location IDs are not allowed'},
                status=status.HTTP_400_BAD_REQUEST
            )

        locations = Location.objects.filter(
            id__in=location_ids,
            is_active=True
        )

        if locations.count() != len(location_ids):
            return Response(
                {'error': 'One or more locations are invalid or inactive'},
                status=status.HTTP_400_BAD_REQUEST
            )

    serializer = JobSerializer(
        job,
        data=request.data,
        partial=(request.method == 'PATCH')
    )

    if serializer.is_valid():

        with transaction.atomic():

            serializer.save()

            if location_ids is not None:

                JobLocation.objects.filter(job=job).delete()

                for location in locations:
                    JobLocation.objects.create(
                        job=job,
                        location=location
                    )

        return Response(
            JobSerializer(job).data,
            status=status.HTTP_200_OK
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )





def missing_for_publish(job):

    # The required details this job doesn't have yet
    required = {
        'title': job.title.strip(),
        'category': job.category_id,
        'employment type': job.employment_type,
        'work mode': job.work_mode,
        'description': (job.description or '').strip(),
        'last date': job.last_date,
    }

    missing = [name for name, value in required.items() if not value]

    # A remote job needs no location
    if (
        job.work_mode != 'REMOTE' and
        not job.locations.filter(is_active=True).exists()
    ):
        missing.append('location')

    return missing


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def job_publish(request, job_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        job = Job.objects.select_related('company').get(id=job_id)
    except Job.DoesNotExist:
        return Response(
            {'error': 'Job not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    if job.status == 'OPEN':
        return Response(
            {'error': 'Job is already published'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if job.status == 'CLOSED':
        return Response(
            {'error': 'Closed jobs cannot be published again'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not job.company.is_active:
        return Response(
            {'error': 'Cannot publish a job for an inactive company'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if job.last_date and job.last_date < timezone.localdate():
        return Response(
            {'error': 'Application deadline has already passed'},
            status=status.HTTP_400_BAD_REQUEST
        )

    missing = missing_for_publish(job)

    if missing:
        return Response(
            {'error': 'Add these before publishing: ' + ', '.join(missing)},
            status=status.HTTP_400_BAD_REQUEST
        )

    job.status = 'OPEN'
    job.published_at = timezone.now()
    job.save(update_fields=['status', 'published_at', 'updated_at'])

    return Response(
        {
            'message': 'Job published successfully',
            'job_id': job.id,
            'status': job.status,
            'published_at': job.published_at
        },
        status=status.HTTP_200_OK
    )





@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def job_close(request, job_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return Response(
            {'error': 'Job not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    if job.status == 'CLOSED':
        return Response(
            {'error': 'Job is already closed'},
            status=status.HTTP_400_BAD_REQUEST
        )

    job.status = 'CLOSED'
    job.closed_at = timezone.now()
    job.closed_by = request.user

    job.save(
        update_fields=[
            'status',
            'closed_at',
            'closed_by',
            'updated_at'
        ]
    )

    return Response(
        {
            'message': 'Job closed successfully',
            'job_id': job.id,
            'status': job.status,
            'closed_at': job.closed_at,
            'closed_by': request.user.username
        },
        status=status.HTTP_200_OK
    )




@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def job_reopen(request, job_id):

    if not has_permission(request.user, 'MANAGE_JOBS'):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        job = Job.objects.select_related('company').get(id=job_id)
    except Job.DoesNotExist:
        return Response(
            {'error': 'Job not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    if job.status != 'CLOSED':
        return Response(
            {'error': 'Only closed jobs can be reopened'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not job.company.is_active:
        return Response(
            {'error': 'Cannot reopen a job for an inactive company'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if job.last_date and job.last_date < timezone.localdate():
        return Response(
            {'error': 'Application deadline has already passed'},
            status=status.HTTP_400_BAD_REQUEST
        )

    missing = missing_for_publish(job)

    if missing:
        return Response(
            {'error': 'Add these before reopening: ' + ', '.join(missing)},
            status=status.HTTP_400_BAD_REQUEST
        )

    job.status = 'OPEN'
    job.published_at = timezone.now()
    job.closed_at = None
    job.closed_by = None

    job.save(
        update_fields=[
            'status',
            'published_at',
            'closed_at',
            'closed_by',
            'updated_at'
        ]
    )

    return Response(
        {
            'message': 'Job reopened successfully',
            'job_id': job.id,
            'status': job.status,
            'published_at': job.published_at
        },
        status=status.HTTP_200_OK
    )






@api_view(['GET'])
@permission_classes([AllowAny])
def public_job_list(request):
    today = timezone.localdate()

    jobs = Job.objects.visible_to_applicants().filter(
        Q(last_date__isnull=True) | Q(last_date__gte=today)
    ).select_related(
        'company', 'category', 'company__industry'
    ).prefetch_related(
        'locations'
    )

    # Search by job title or company name
    search = request.query_params.get('search')

    if search:
        jobs = jobs.filter(
            Q(title__icontains=search) |
            Q(
                company__name__icontains=search,
                company__show_name=True,
                client_name_hidden=False
            )
        )

    # Filter by category
    category_id = request.query_params.get('category')

    if category_id:
        if category_id.isdigit():
            jobs = jobs.filter(category_id=int(category_id))
        else:
            return Response(
                {'error': 'Invalid category ID'},
                status=status.HTTP_400_BAD_REQUEST
            )

    # Filter by industry
    industry_id = request.query_params.get('industry')

    if industry_id:
        if industry_id.isdigit():
            jobs = jobs.filter(
                company__industry_id=int(industry_id)
            )
        else:
            return Response(
                {'error': 'Invalid industry ID'},
                status=status.HTTP_400_BAD_REQUEST
            )

    # Filter by location
    location = request.query_params.get('location')

    if location:
        if location.isdigit():
            jobs = jobs.filter(
                locations__id=int(location),
                locations__is_active=True
            )
        else:
            jobs = jobs.filter(
                Q(locations__name__icontains=location) |
                Q(locations__state__icontains=location),
                locations__is_active=True
            )

    # Filter by employment type
    employment_type = request.query_params.get('employment_type')

    if employment_type:
        jobs = jobs.filter(employment_type=employment_type)

    # Filter by work mode
    work_mode = request.query_params.get('work_mode')

    if work_mode:
        jobs = jobs.filter(work_mode=work_mode)

    # Filter by experience
    experience = request.query_params.get('experience')

    if experience:
        jobs = jobs.filter(experience_min__lte=experience)

    jobs = jobs.distinct().order_by('-published_at')

    paginator = PageNumberPagination()
    paginator.page_size = 10

    paginated_jobs = paginator.paginate_queryset(jobs, request)

    serializer = PublicJobSerializer(paginated_jobs, many=True)

    return paginator.get_paginated_response(serializer.data)






@api_view(['GET'])
@permission_classes([AllowAny])
def public_job_detail(request, job_id):

    today = timezone.localdate()

    try:
        job = Job.objects.visible_to_applicants().select_related(
            'company',
            'category'
        ).get(id=job_id)

    except Job.DoesNotExist:
        return Response(
            {'error': 'Job not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    if job.last_date and job.last_date < today:
        return Response(
            {'error': 'This job application deadline has passed'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = PublicJobSerializer(job)

    return Response(
        serializer.data,
        status=status.HTTP_200_OK
    )



@api_view(['GET'])
@permission_classes([AllowAny])
def public_category_list(request):

    categories = Category.objects.filter(
        is_active=True
    ).order_by('name')

    serializer = CategorySerializer(
        categories,
        many=True
    )

    return Response(
        serializer.data,
        status=status.HTTP_200_OK
    )



@api_view(['GET'])
@permission_classes([AllowAny])
def public_category_list(request):

    categories = Category.objects.filter(
        is_active=True
    ).order_by('name')

    serializer = CategorySerializer(
        categories,
        many=True
    )

    return Response(
        serializer.data,
        status=status.HTTP_200_OK
    )



@api_view(['GET'])
@permission_classes([AllowAny])
def public_industry_list(request):

    industries = Industry.objects.filter(
        is_active=True
    ).order_by('name')

    serializer = IndustrySerializer(
        industries,
        many=True
    )

    return Response(
        serializer.data,
        status=status.HTTP_200_OK
    )



@api_view(['GET'])
@permission_classes([AllowAny])
def public_location_list(request):

    locations = Location.objects.filter(
        is_active=True
    ).order_by('state', 'name')

    serializer = LocationSerializer(
        locations,
        many=True
    )

    return Response(
        serializer.data,
        status=status.HTTP_200_OK
    )
