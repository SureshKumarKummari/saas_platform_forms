from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Tenant', {'fields': ('tenant', 'role')}),
    )
    list_display = ('username', 'email', 'tenant', 'role', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_superuser')
