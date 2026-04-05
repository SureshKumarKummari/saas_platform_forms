from rest_framework import permissions


class HasTenant(permissions.BasePermission):
    message = 'Authenticated user must belong to a tenant.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and getattr(request.user, 'tenant_id', None) is not None
        )
