from django.db import models


class Workflow(models.Model):
    form = models.ForeignKey(
        'forms.Form',
        on_delete=models.CASCADE,
        related_name='workflows',
    )
    action_type = models.CharField(max_length=50)
    config = models.JSONField(default=dict)

    def __str__(self):
        return f'{self.action_type} for form {self.form_id}'
