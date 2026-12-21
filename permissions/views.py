
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from django.contrib.auth.models import User
from django.db import transaction

from accounts.models import Role
from .models import Permission, UserPermission, RolePermission, PermissionChange
from .utils import has_permission



def can_manage_user_permissions(request_user, target_user):
    try:
        requester_profile = request_user.profile
        target_profile = target_user.profile
    except Exception:
        return False

    if requester_profile.deleted_at is not None:
        return False

    if target_profile.deleted_at is not None:
        return False

    requester_role = requester_profile.role.name
    target_role = target_profile.role.name

    if requester_role == 'SYSTEM_ADMIN':
        return target_role in ['ADMIN', 'STAFF']

    if requester_role == 'ADMIN':
        return target_role == 'STAFF'

    return False

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_user_permission(request):

    # Only System Admin can manage permissions
    try:
        profile = request.user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_403_FORBIDDEN
        )

    if profile.deleted_at is not None or profile.role.name not in ['SYSTEM_ADMIN', 'ADMIN']:
        return Response(
            {'message': 'You do not have permission to manage user permissions.'},
            status=status.HTTP_403_FORBIDDEN
        )

    user_id = request.data.get('user_id')
    permission_id = request.data.get('permission_id')
    is_granted = request.data.get('is_granted')

    if user_id is None or permission_id is None or not isinstance(is_granted, bool):
        return Response(
            {'message': 'user_id, permission_id and boolean is_granted are required.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        target_user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response(
            {'message': 'User not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if not hasattr(target_user, 'profile'):
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if target_user.profile.deleted_at is not None:
        return Response(
            {'message': 'Cannot update permissions for a deleted user.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Only Admin and Staff permissions can be overridden
    if not can_manage_user_permissions(request.user, target_user):
        return Response(
            {'message': 'You cannot manage permissions for this user.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        permission = Permission.objects.get(id=permission_id)
    except Permission.DoesNotExist:
        return Response(
            {'message': 'Permission not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Account creation restrictions cannot be overridden
    if target_user.profile.role.name == 'ADMIN' and permission.code == 'CREATE_SYSTEM_ADMIN_ACCOUNT':
        return Response(
            {'message': 'Admin cannot create System Admin accounts.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if target_user.profile.role.name == 'STAFF' and permission.code in [
        'CREATE_SYSTEM_ADMIN_ACCOUNT',
        'CREATE_ADMIN_ACCOUNT'
    ]:
        return Response(
            {'message': 'Staff cannot create System Admin or Admin accounts.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    with transaction.atomic():

        user_permission, created = UserPermission.objects.get_or_create(
            user=target_user,
            permission=permission,
            defaults={
                'is_granted': is_granted,
                'set_by': request.user
            }
        )

        if created:
            old_value = None
        else:
            old_value = user_permission.is_granted

            user_permission.is_granted = is_granted
            user_permission.set_by = request.user
            user_permission.save()

        if old_value != is_granted:
            PermissionChange.objects.create(
                scope='USER',
                target_user=target_user,
                permission=permission,
                old_value=old_value,
                new_value=is_granted,
                changed_by=request.user
            )

    return Response(
        {
            'message': 'User permission updated successfully.',
            'username': target_user.username,
            'permission': permission.code,
            'is_granted': is_granted
        },
        status=status.HTTP_200_OK
    )




@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_permissions(request, user_id):

    # Only System Admin can view user permissions
    try:
        profile = request.user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_403_FORBIDDEN
        )

    if profile.deleted_at is not None or profile.role.name not in ['SYSTEM_ADMIN', 'ADMIN']:
        return Response(
            {'message': 'You do not have permission to view user permissions.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        target_user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response(
            {'message': 'User not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if not hasattr(target_user, 'profile'):
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if target_user.profile.deleted_at is not None:
        return Response(
            {'message': 'User account is deleted.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not can_manage_user_permissions(request.user, target_user):
        return Response(
            {'message': 'You cannot view permissions for this user.'},
            status=status.HTTP_403_FORBIDDEN
        )

    permissions = Permission.objects.all()

    role_permissions = RolePermission.objects.filter(
        role=target_user.profile.role
    )

    user_permissions = UserPermission.objects.filter(
        user=target_user
    )

    role_permission_dict = {
        rp.permission_id: rp.is_granted
        for rp in role_permissions
    }

    user_permission_dict = {
        up.permission_id: up.is_granted
        for up in user_permissions
    }

    result = []

    for permission in permissions:

        default_value = role_permission_dict.get(
            permission.id,
            False
        )

        if permission.id in user_permission_dict:
            effective_value = user_permission_dict[permission.id]
            source = 'USER'
        else:
            effective_value = default_value
            source = 'ROLE'

        result.append({
            'permission_id': permission.id,
            'permission_code': permission.code,
            'default_permission': default_value,
            'is_granted': effective_value,
            'source': source
        })

    return Response(
        {
            'username': target_user.username,
            'role': target_user.profile.role.name,
            'permissions': result
        },
        status=status.HTTP_200_OK
    )



@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reset_user_permissions(request, user_id):

    # Only System Admin can reset permissions
    try:
        profile = request.user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_403_FORBIDDEN
        )

    if profile.deleted_at is not None or profile.role.name not in ['SYSTEM_ADMIN', 'ADMIN']:
        return Response(
            {'message': 'You do not have permission to reset user permissions.'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Get target user
    try:
        target_user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response(
            {'message': 'User not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    try:
        target_profile = target_user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if target_profile.deleted_at is not None:
        return Response(
            {'message': 'Cannot reset permissions for a deleted user.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Only Admin and Staff permissions can be reset
    if not can_manage_user_permissions(request.user, target_user):
        return Response(
            {'message': 'You cannot reset permissions for this user.'},
            status=status.HTTP_403_FORBIDDEN
        )

    with transaction.atomic():

        user_permissions = UserPermission.objects.filter(
            user=target_user
        ).select_related('permission')

        for user_permission in user_permissions:

            PermissionChange.objects.create(
                scope='USER',
                target_user=target_user,
                permission=user_permission.permission,
                old_value=user_permission.is_granted,
                new_value=None,
                changed_by=request.user
            )

        user_permissions.delete()

    return Response(
        {
            'message': 'User permissions reset successfully.',
            'username': target_user.username
        },
        status=status.HTTP_200_OK
    )



@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_role_permission(request):

    try:
        profile = request.user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_403_FORBIDDEN
        )

    if profile.deleted_at is not None or profile.role.name != 'SYSTEM_ADMIN':
        return Response(
            {'message': 'Only System Admin can update role permissions.'},
            status=status.HTTP_403_FORBIDDEN
        )

    role_id = request.data.get('role_id')
    permission_id = request.data.get('permission_id')
    is_granted = request.data.get('is_granted')

    if not role_id or not permission_id or not isinstance(is_granted, bool):
        return Response(
            {'message': 'role_id, permission_id and a boolean is_granted are required.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        role = Role.objects.get(id=role_id)
    except Role.DoesNotExist:
        return Response(
            {'message': 'Role not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if role.name not in ['ADMIN', 'STAFF']:
        return Response(
            {'message': 'Only ADMIN and STAFF role permissions can be changed.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        permission = Permission.objects.get(id=permission_id)
    except Permission.DoesNotExist:
        return Response(
            {'message': 'Permission not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    if role.name == 'ADMIN' and permission.code == 'CREATE_SYSTEM_ADMIN_ACCOUNT':
        is_granted = False

    if role.name == 'STAFF' and permission.code in [
        'CREATE_SYSTEM_ADMIN_ACCOUNT',
        'CREATE_ADMIN_ACCOUNT'
    ]:
        is_granted = False

    with transaction.atomic():

        role_permission = RolePermission.objects.filter(
            role=role,
            permission=permission
        ).first()

        if role_permission:
            old_value = role_permission.is_granted

            if old_value != is_granted:
                role_permission.is_granted = is_granted
                role_permission.updated_by = request.user
                role_permission.save()

                PermissionChange.objects.create(
                    scope='ROLE',
                    role=role,
                    target_user=None,
                    permission=permission,
                    old_value=old_value,
                    new_value=is_granted,
                    changed_by=request.user
                )

        else:
            RolePermission.objects.create(
                role=role,
                permission=permission,
                is_granted=is_granted,
                updated_by=request.user
            )

            PermissionChange.objects.create(
                scope='ROLE',
                role=role,
                target_user=None,
                permission=permission,
                old_value=None,
                new_value=is_granted,
                changed_by=request.user
            )

    return Response(
        {
            'message': 'Role permission updated successfully.',
            'role': role.name,
            'permission': permission.code,
            'is_granted': is_granted
        },
        status=status.HTTP_200_OK
    )




@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_my_permissions(request):

    user = request.user

    try:
        profile = user.profile
    except Exception:
        return Response(
            {'message': 'User profile not found.'},
            status=status.HTTP_403_FORBIDDEN
        )

    if profile.deleted_at is not None:
        return Response(
            {'message': 'Your account is deleted.'},
            status=status.HTTP_403_FORBIDDEN
        )

    permissions = Permission.objects.all().order_by('id')

    result = []

    for permission in permissions:

        is_granted = has_permission(
            user,
            permission.code
        )

        if profile.role.name == 'SYSTEM_ADMIN':
            source = 'SYSTEM_ADMIN'

        elif UserPermission.objects.filter(
            user=user,
            permission=permission
        ).exists():
            source = 'USER'

        elif RolePermission.objects.filter(
            role=profile.role,
            permission=permission
        ).exists():
            source = 'ROLE'

        else:
            source = 'NONE'

        result.append({
            'permission_id': permission.id,
            'permission_code': permission.code,
            'is_granted': is_granted,
            'source': source
        })

    return Response(
        {
            'username': user.username,
            'role': profile.role.name,
            'permissions': result
        },
        status=status.HTTP_200_OK
    )
