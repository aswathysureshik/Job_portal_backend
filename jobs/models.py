
from django.db import models
from django.conf import settings


class Category(models.Model):

    name = models.CharField(max_length=100, unique=True)

    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'categories'

    def __str__(self):
        return self.name


class Industry(models.Model):

    name = models.CharField(max_length=100, unique=True)

    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'industries'

    def __str__(self):
        return self.name


class Location(models.Model):

    name = models.CharField(max_length=100)

    state = models.CharField(max_length=100)

    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'locations'
        constraints = [
            models.UniqueConstraint(
                fields=['name', 'state'],
                name='unique_location_state'
            )
        ]

    def __str__(self):
        return self.name + ", " + self.state


class Company(models.Model):

    name = models.CharField(max_length=150, unique=True)

    industry = models.ForeignKey(
        Industry,
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )

    location = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    description = models.TextField(null=True, blank=True)

    website = models.URLField(max_length=200, null=True, blank=True)

    address = models.CharField(max_length=300, null=True, blank=True)

    contact_email = models.EmailField(max_length=190, null=True, blank=True)

    phone = models.CharField(max_length=30, null=True, blank=True)

    show_name = models.BooleanField(default=True)

    shown_as = models.CharField(max_length=150, null=True, blank=True)

    show_location = models.BooleanField(default=True)

    show_description = models.BooleanField(default=True)

    show_website = models.BooleanField(default=True)

    show_address = models.BooleanField(default=False)

    show_contact_email = models.BooleanField(default=False)

    show_phone = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'companies'

    def __str__(self):
        return self.name


class JobQuerySet(models.QuerySet):

    def visible_to_applicants(self):

        # The category is optional, so jobs without one stay visible
        return self.filter(
            models.Q(category__isnull=True) |
            models.Q(category__is_active=True),
            status='OPEN',
            company__is_active=True
        )


class Job(models.Model):

    EMPLOYMENT_CHOICES = [
        ('FULL_TIME', 'Full Time'),
        ('PART_TIME', 'Part Time'),
        ('CONTRACT', 'Contract'),
        ('INTERNSHIP', 'Internship'),
    ]

    WORK_MODE_CHOICES = [
        ('ON_SITE', 'On Site'),
        ('HYBRID', 'Hybrid'),
        ('REMOTE', 'Remote'),
    ]

    EDUCATION_CHOICES = [
        ('SCHOOL', 'School'),
        ('HIGHER_SECONDARY', 'Higher Secondary'),
        ('CERTIFICATE', 'Certificate'),
        ('DIPLOMA', 'Diploma'),
        ('DEGREE', 'Degree'),
        ('POSTGRADUATE', 'Postgraduate'),
    ]

    SALARY_PERIOD_CHOICES = [
        ('MONTH', 'Month'),
        ('YEAR', 'Year'),
    ]

    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('OPEN', 'Open'),
        ('CLOSED', 'Closed'),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT
    )

    title = models.CharField(max_length=200)

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )

    employment_type = models.CharField(
        max_length=20,
        choices=EMPLOYMENT_CHOICES,
        null=True,
        blank=True
    )

    work_mode = models.CharField(
        max_length=20,
        choices=WORK_MODE_CHOICES,
        null=True,
        blank=True
    )

    openings = models.PositiveSmallIntegerField(default=1)

    experience_min = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True
    )

    experience_max = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True
    )

    min_education = models.CharField(
        max_length=30,
        choices=EDUCATION_CHOICES,
        null=True,
        blank=True
    )

    key_skills = models.CharField(
        max_length=500,
        null=True,
        blank=True
    )

    salary_min = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    salary_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    salary_period = models.CharField(
        max_length=10,
        choices=SALARY_PERIOD_CHOICES,
        null=True,
        blank=True
    )

    salary_hidden = models.BooleanField(default=False)

    description = models.TextField(null=True, blank=True)

    last_date = models.DateField(null=True, blank=True)

    login_required = models.BooleanField(default=False)

    client_name_hidden = models.BooleanField(default=False)

    client_shown_as = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='DRAFT'
    )

    published_at = models.DateTimeField(null=True, blank=True)

    closed_at = models.DateTimeField(null=True, blank=True)

    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='closed_jobs'
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_jobs'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    form = models.OneToOneField(
        'forms.Form',
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )

    locations = models.ManyToManyField(
        Location,
        through='JobLocation'
    )

    objects = JobQuerySet.as_manager()

    class Meta:
        db_table = 'jobs'
        indexes = [
            models.Index(fields=['status', 'last_date']),
            models.Index(fields=['status', 'published_at']),
            models.Index(fields=['company', 'created_at']),
            models.Index(fields=['category']),
            models.Index(fields=['employment_type']),
            models.Index(fields=['work_mode']),
            models.Index(fields=['experience_min', 'experience_max']),
            models.Index(fields=['salary_min', 'salary_max']),
        ]

    def __str__(self):
        return self.title

    @property
    def hides_company_name(self):

        # Hidden for the whole company, or only for this job
        return self.client_name_hidden or not self.company.show_name

    @property
    def company_name_for_applicants(self):

        # The company name that applicants may see
        if not self.hides_company_name:
            return self.company.name

        if self.client_name_hidden and self.client_shown_as:
            return self.client_shown_as

        return self.company.shown_as or 'A confidential company'


class JobLocation(models.Model):

    job = models.ForeignKey(
        Job,
        on_delete=models.PROTECT
    )

    location = models.ForeignKey(
        Location,
        on_delete=models.PROTECT
    )

    class Meta:
        db_table = 'job_locations'
        constraints = [
            models.UniqueConstraint(
                fields=['job', 'location'],
                name='unique_job_location'
            )
        ]

    def __str__(self):
        return self.job.title + " - " + self.location.name
