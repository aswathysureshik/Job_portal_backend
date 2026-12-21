
from .models import RolePermission, UserPermission


# These only work together with VIEW_APPLICANTS
NEED_VIEW_APPLICANTS = ['DOWNLOAD_DATA', 'MARK_SENT']


def has_permission(user, permission_code):

    if permission_code in NEED_VIEW_APPLICANTS:
        if not has_permission(user, 'VIEW_APPLICANTS'):
            return False

    if not user.is_authenticated:
        return False

    try:
        profile = user.profile
    except Exception:
        return False

    if profile.deleted_at is not None:
        return False

    # System Admin has full access
    if profile.role.name == "SYSTEM_ADMIN":
        return True

    # Check individual user permission first
    user_permission = UserPermission.objects.filter(
        user=user,
        permission__code=permission_code
    ).first()

    if user_permission:
        return user_permission.is_granted

    # Check role permission
    role_permission = RolePermission.objects.filter(
        role=profile.role,
        permission__code=permission_code
    ).first()

    if role_permission:
        return role_permission.is_granted

    return False

