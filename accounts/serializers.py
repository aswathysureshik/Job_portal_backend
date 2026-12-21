
from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError

from .models import UserProfile, Role
import hashlib
from django.utils import timezone
from .models import UserToken
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken
)


def end_all_logins(user):
    # Blacklist every refresh token issued to this user
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)


class ApplicantRegisterSerializer(serializers.Serializer):

    full_name = serializers.CharField(max_length=120)
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(max_length=254)

    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

    def validate_full_name(self, value):
        return value.strip()

    def validate_username(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Username cannot be empty."
            )

        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(
                "This username is already taken."
            )

        return value

    def validate_email(self, value):

        value = value.strip().lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return value

    @transaction.atomic
    def create(self, validated_data):

        applicant_role = Role.objects.get(name='APPLICANT')

        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password']
        )

        UserProfile.objects.create(
            user=user,
            role=applicant_role,
            full_name=validated_data['full_name']
        )

        return user




class LoginSerializer(serializers.Serializer):

    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):

        from django.utils import timezone
        from datetime import timedelta

        username = data.get('username').strip()
        password = data.get('password')

        profile = UserProfile.objects.select_related(
            'user', 'role'
        ).filter(
            user__username__iexact=username
        ).first()

        if profile is None:
            raise serializers.ValidationError(
                "Invalid username or password."
            )

        if profile.deleted_at is not None or not profile.user.is_active:
            raise serializers.ValidationError(
                "This account is inactive."
            )

        now = timezone.now()

        # Check whether account is locked
        if profile.locked_until is not None:

            if profile.locked_until > now:
                raise serializers.ValidationError(
                    "Your account is temporarily locked. Please try again later."
                )

            # Lock period has expired
            profile.failed_login_count = 0
            profile.locked_until = None
            profile.save(
                update_fields=[
                    'failed_login_count',
                    'locked_until'
                ]
            )

        user = authenticate(
            username=profile.user.username,
            password=password
        )

        if user is None:

            profile.failed_login_count += 1

            # Lock account after 5 failed attempts
            if profile.failed_login_count >= 5:

                profile.locked_until = now + timedelta(minutes=15)

            profile.save(
                update_fields=[
                    'failed_login_count',
                    'locked_until'
                ]
            )

            if profile.locked_until is not None:
                raise serializers.ValidationError(
                    "Too many failed attempts. Your account is locked for 15 minutes."
                )

            remaining = 5 - profile.failed_login_count

            raise serializers.ValidationError(
                f"Invalid username or password. {remaining} attempts remaining."
            )

        # Check email verification for applicants
        if (
            profile.role.name == 'APPLICANT'
            and profile.email_verified_at is None
        ):
            raise serializers.ValidationError(
                "Please verify your email before logging in."
            )

        # Successful login
        profile.failed_login_count = 0
        profile.locked_until = None

        profile.save(
            update_fields=[
                'failed_login_count',
                'locked_until'
            ]
        )

        refresh = RefreshToken.for_user(user)

        data['user'] = user
        data['profile'] = profile
        data['refresh'] = str(refresh)
        data['access'] = str(refresh.access_token)

        return data




class LogoutSerializer(serializers.Serializer):

    refresh = serializers.CharField()

    def validate(self, data):

        try:
            token = RefreshToken(data['refresh'])
            token.blacklist()

        except Exception:
            raise serializers.ValidationError(
                "Invalid or expired refresh token."
            )

        return data


class ChangePasswordSerializer(serializers.Serializer):

    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

    def validate(self, data):

        user = self.context['request'].user

        if not user.check_password(data['current_password']):
            raise serializers.ValidationError({
                'current_password': 'Current password is incorrect.'
            })

        return data

    def save(self, **kwargs):

        user = self.context['request'].user

        user.set_password(self.validated_data['new_password'])
        user.save(update_fields=['password'])
        end_all_logins(user)

        return user


class UserAccountCreateSerializer(serializers.Serializer):

    full_name = serializers.CharField(max_length=120)
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(max_length=254)

    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

    role_id = serializers.IntegerField()

    def validate_full_name(self, value):
        return value.strip()

    def validate_username(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Username cannot be empty."
            )

        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(
                "This username is already taken."
            )

        return value

    def validate_email(self, value):

        value = value.strip().lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return value

    def validate_role_id(self, value):

        try:
            role = Role.objects.get(id=value)
        except Role.DoesNotExist:
            raise serializers.ValidationError(
                "Invalid role."
            )

        if role.name not in ['ADMIN', 'STAFF']:
            raise serializers.ValidationError(
                "Only Admin and Staff accounts can be created."
            )

        return value

    @transaction.atomic
    def create(self, validated_data):

        role = Role.objects.get(
            id=validated_data['role_id']
        )

        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password']
        )

        UserProfile.objects.create(
            user=user,
            role=role,
            full_name=validated_data['full_name']
        )

        return user




class ForgotPasswordSerializer(serializers.Serializer):

    email = serializers.EmailField()

    def validate_email(self, value):
        return value.strip().lower()





class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)

    def validate(self, data):
        import hashlib
        from django.utils import timezone
        from django.contrib.auth.password_validation import (
            validate_password,
            get_default_password_validators
        )
        from django.core.exceptions import ValidationError

        token_hash = hashlib.sha256(
            data['token'].encode()
        ).hexdigest()

        token_record = UserToken.objects.filter(
            token_hash=token_hash,
            type='PASSWORD_RESET',
            used_at__isnull=True,
            expires_at__gt=timezone.now()
        ).select_related('user').first()

        if token_record is None:
            raise serializers.ValidationError(
                "Invalid or expired password reset link."
            )

        if not token_record.user.is_active:
            raise serializers.ValidationError(
                "This account is inactive."
            )

        # Apply the same password validators as registration,
        # except the username similarity validator.
        validators = get_default_password_validators()

        for validator in validators:
            if validator.__class__.__name__ == 'UserAttributeSimilarityValidator':
                continue

            try:
                validator.validate(
                    data['new_password'],
                    token_record.user
                )
            except ValidationError as error:
                raise serializers.ValidationError({
                    'new_password': error.messages
                })

        data['token_record'] = token_record

        return data

    def save(self, **kwargs):
        from django.db import transaction

        with transaction.atomic():
            token_record = UserToken.objects.select_for_update().get(
                id=self.validated_data['token_record'].id
            )

            from django.utils import timezone

            if (
                token_record.used_at is not None or
                token_record.expires_at <= timezone.now()
            ):
                raise serializers.ValidationError(
                    "Invalid or expired password reset link."
                )

            user = token_record.user
            user.set_password(self.validated_data['new_password'])
            user.save(update_fields=['password'])
            end_all_logins(user)

            token_record.used_at = timezone.now()
            token_record.save(update_fields=['used_at'])

            UserToken.objects.filter(
                user=user,
                type='PASSWORD_RESET',
                used_at__isnull=True
            ).exclude(
                id=token_record.id
            ).update(used_at=timezone.now())

        return user



class UserAccountUpdateSerializer(serializers.Serializer):

    full_name = serializers.CharField(max_length=120)
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()

    def validate_username(self, value):
        user_id = self.context.get('user_id')

        if User.objects.filter(
            username__iexact=value
        ).exclude(id=user_id).exists():
            raise serializers.ValidationError(
                "This username is already taken."
            )

        return value

    def validate_email(self, value):
        user_id = self.context.get('user_id')

        if User.objects.filter(
            email__iexact=value
        ).exclude(id=user_id).exists():
            raise serializers.ValidationError(
                "This email is already registered."
            )

        return value

    def update(self, instance, validated_data):

        user = instance.user

        user.username = validated_data['username']
        user.email = validated_data['email']
        user.save()

        instance.full_name = validated_data['full_name']
        instance.save(update_fields=['full_name'])

        return instance
