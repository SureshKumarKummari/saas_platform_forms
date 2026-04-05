from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from tenants.models import Tenant

from .models import Form, FormField
from .validation import validate_field_submission, validate_api_submission

User = get_user_model()


class FieldValidationTests(TestCase):
    def test_radio_requires_choice(self):
        f = FormField(
            label='Size',
            field_type='radio',
            required=True,
            config={'choices': ['S', 'M']},
        )
        v, err = validate_field_submission(f, '', None, None)
        self.assertIsNone(v)
        self.assertIsNotNone(err)

    def test_file_extension_rejected(self):
        f = FormField(
            label='Doc',
            field_type='file',
            required=True,
            config={'allowed_extensions': ['.pdf']},
        )
        up = SimpleUploadedFile('x.exe', b'abc', content_type='application/octet-stream')
        v, err = validate_field_submission(f, None, None, up)
        self.assertIsNone(v)
        self.assertIn('not allowed', err)

    def test_api_submit_validates_labels(self):
        user = User.objects.create_user(username='u', password='x')
        tenant = Tenant.objects.create(name='T', owner=user)
        form = Form.objects.create(title='F', tenant=tenant)
        FormField.objects.create(
            form=form,
            label='Name',
            field_type='text',
            required=True,
            config={'min_length': 2},
        )
        cleaned, errors = validate_api_submission(form, {})
        self.assertTrue(errors)
        cleaned2, errors2 = validate_api_submission(form, {'Name': 'Al'})
        self.assertFalse(errors2)
        self.assertEqual(cleaned2['Name'], 'Al')


class FormModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='u1', password='x')
        self.tenant = Tenant.objects.create(name='T1', owner=self.user)
        self.user.tenant = self.tenant
        self.user.save(update_fields=['tenant'])

    def test_form_and_field_ordering(self):
        form = Form.objects.create(title='F', tenant=self.tenant)
        FormField.objects.create(
            form=form,
            label='A',
            field_type='text',
            order=2,
        )
        FormField.objects.create(
            form=form,
            label='B',
            field_type='text',
            order=1,
        )
        labels = [f.label for f in form.fields.all()]
        self.assertEqual(labels, ['B', 'A'])
