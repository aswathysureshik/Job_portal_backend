
from rest_framework import serializers

from .models import (
    Category,
    Industry,
    Location,
    Company,
    Job,
    JobLocation
)

from permissions.utils import has_permission

# These decide what applicants see of a company
COMPANY_VISIBILITY_FIELDS = [
    'show_name',
    'shown_as',
    'show_location',
    'show_description',
    'show_website',
    'show_address',
    'show_contact_email',
    'show_phone',
]


class CategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = Category
        fields = '__all__'
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']


class IndustrySerializer(serializers.ModelSerializer):

    class Meta:
        model = Industry
        fields = '__all__'
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']


class LocationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Location
        fields = '__all__'
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']


class CompanySerializer(serializers.ModelSerializer):

    class Meta:
        model = Company
        fields = '__all__'
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']

    def get_fields(self):

        fields = super().get_fields()
        request = self.context.get('request')

        # DRF ignores read-only fields when it saves
        if request is None or not has_permission(
            request.user, 'SET_COMPANY_VISIBILITY'
        ):
            for name in COMPANY_VISIBILITY_FIELDS:
                fields[name].read_only = True

        return fields


class JobLocationSerializer(serializers.ModelSerializer):

    class Meta:
        model = JobLocation
        fields = '__all__'


class JobSerializer(serializers.ModelSerializer):

    class Meta:
        model = Job
        fields = '__all__'
        read_only_fields = [
            'id',
            'status',  # only publish, close and reopen change it
            'created_by',
            'created_at',
            'updated_at',
            'published_at',
            'closed_at',
            'closed_by'
        ]

    def validate(self, attrs):

        # The company and category are locked once people have applied.
        # An empty category can still be filled in
        if self.instance and self.instance.application_set.exists():

            for name in ['company', 'category']:

                now = getattr(self.instance, name)

                if now and name in attrs and attrs[name] != now:
                    raise serializers.ValidationError({
                        name: 'This job already has applications.'
                    })

        return attrs



class PublicCompanySerializer(serializers.ModelSerializer):

    industry_name = serializers.CharField(
        source='industry.name',
        read_only=True
    )

    class Meta:
        model = Company
        fields = [
            'id',
            'name',
            'industry_name',
            'location',
            'description',
            'website',
            'address',
            'contact_email',
            'phone'
        ]

    def to_representation(self, instance):

        data = super().to_representation(instance)

        # A hidden company shows its short description and industry only
        if not instance.show_name:
            return {
                'name': instance.shown_as,
                'industry_name': data.get('industry_name'),
            }

        if not instance.show_location:
            data.pop('location')

        if not instance.show_description:
            data.pop('description')

        if not instance.show_website:
            data.pop('website')

        if not instance.show_address:
            data.pop('address')

        if not instance.show_contact_email:
            data.pop('contact_email')

        if not instance.show_phone:
            data.pop('phone')

        return data



class PublicJobSerializer(serializers.ModelSerializer):

    company = PublicCompanySerializer(read_only=True)

    category_name = serializers.CharField(
        source='category.name',
        read_only=True
    )

    locations = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = [
            'id',
            'company',
            'title',
            'category_name',
            'employment_type',
            'work_mode',
            'openings',
            'experience_min',
            'experience_max',
            'min_education',
            'key_skills',
            'salary_min',
            'salary_max',
            'salary_period',
            'salary_hidden',
            'description',
            'last_date',
            'login_required',
            'client_name_hidden',
            'client_shown_as',
            'published_at',
            'locations'
        ]

    def get_locations(self, obj):

        locations = obj.locations.filter(is_active=True)

        return LocationSerializer(
            locations,
            many=True
        ).data

    def to_representation(self, instance):

        data = super().to_representation(instance)

        if instance.salary_hidden:
            data.pop('salary_min')
            data.pop('salary_max')
            data.pop('salary_period')

        if instance.hides_company_name:
            data['company'] = {
                'name': instance.company_name_for_applicants,
                'industry_name': data['company'].get('industry_name'),
            }

        return data
