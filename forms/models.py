import uuid

from django.db import models


class Form(models.Model):
    title = models.CharField(max_length=255)
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        related_name='forms',
    )
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class FormField(models.Model):
    form = models.ForeignKey(Form, on_delete=models.CASCADE, related_name='fields')
    field_type = models.CharField(max_length=50)
    label = models.CharField(max_length=255)
    required = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    config = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f'{self.label} ({self.field_type})'

    def file_accept_attr(self):
        """HTML `accept` string from config (e.g. `.pdf,.png`)."""
        raw = (self.config or {}).get('allowed_extensions')
        if not raw:
            return ''
        if isinstance(raw, list):
            parts = [str(p).strip() for p in raw if str(p).strip()]
        else:
            parts = [p.strip() for p in str(raw).replace(',', ' ').split() if p.strip()]
        normed = []
        for p in parts:
            p = p.lower()
            if not p.startswith('.'):
                p = '.' + p
            normed.append(p)
        return ','.join(normed)
