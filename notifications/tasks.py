import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task
def send_email(response_id):
    from responses.models import Response

    try:
        response = Response.objects.select_related('form', 'form__tenant').get(pk=response_id)
    except Response.DoesNotExist:
        logger.warning('send_email: Response %s not found', response_id)
        return

    to = (response.form.tenant.owner.email or '').strip()
    if not to:
        logger.info(
            'send_email: skip response %s (owner has no email)',
            response_id,
        )
        return

    subject = f'New submission: {response.form.title}'
    body = f'Submission data:\n{response.data}'

    try:
        from django.core.mail import send_mail
        from django.conf import settings

        send_mail(
            subject,
            body,
            settings.DEFAULT_FROM_EMAIL,
            [to],
            fail_silently=False,
        )
    except Exception:
        logger.exception('send_email failed for response %s', response_id)
