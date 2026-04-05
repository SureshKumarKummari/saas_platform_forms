from django.contrib import admin

from .models import Form, FormField


class FormFieldInline(admin.TabularInline):
    model = FormField
    extra = 0
    fields = ('label', 'field_type', 'required', 'order', 'config')


@admin.register(Form)
class FormAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'tenant', 'public_id', 'created_at')
    inlines = [FormFieldInline]


@admin.register(FormField)
class FormFieldAdmin(admin.ModelAdmin):
    list_display = ('id', 'form', 'label', 'field_type', 'required', 'order')
