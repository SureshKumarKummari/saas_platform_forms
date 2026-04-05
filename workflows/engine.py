def handle_submission(response):
    from workflows.models import Workflow

    from notifications.tasks import send_email

    for wf in Workflow.objects.filter(form=response.form):
        if wf.action_type == 'email':
            send_email.delay(response.id)
