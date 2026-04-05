from django.db import models


class Response(models.Model):
    form = models.ForeignKey(
        'forms.Form',
        on_delete=models.CASCADE,
        related_name='responses',
    )
    data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Response {self.pk} for {self.form_id}'
