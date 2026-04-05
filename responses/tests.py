from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from forms.models import Form
from tenants.models import Tenant
from workflows.engine import handle_submission
from workflows.models import Workflow

from .models import Response

User = get_user_model()


@override_settings(CELERY_TASK_ALWAYS_EAGER=True)
class WorkflowEngineTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='o', password='x', email='o@test.com')
        self.tenant = Tenant.objects.create(name='T', owner=self.user)
        self.user.tenant = self.tenant
        self.user.save(update_fields=['tenant'])
        self.form = Form.objects.create(title='F', tenant=self.tenant)

    def test_email_workflow_queues_task(self):
        Workflow.objects.create(
            form=self.form,
            action_type='email',
            config={'template': 'default'},
        )
        response = Response.objects.create(form=self.form, data={'q': '1'})
        handle_submission(response)
