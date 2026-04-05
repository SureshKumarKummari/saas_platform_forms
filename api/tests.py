from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from forms.models import Form, FormField
from tenants.models import Tenant

User = get_user_model()


class FormAPITests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='apiuser', password='secret')
        self.tenant = Tenant.objects.create(name='API Co', owner=self.user)
        self.user.tenant = self.tenant
        self.user.save(update_fields=['tenant'])
        self.client = APIClient()

    def test_jwt_login_and_list_forms(self):
        url = reverse('token_obtain_pair')
        res = self.client.post(
            url,
            {'username': 'apiuser', 'password': 'secret'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        token = res.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        Form.objects.create(title='One', tenant=self.tenant)
        list_url = reverse('form-list')
        res2 = self.client.get(list_url)
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res2.data), 1)

    def test_submit_without_auth(self):
        form = Form.objects.create(title='Public', tenant=self.tenant)
        url = reverse('form-submit', kwargs={'pk': form.pk})
        res = self.client.post(url, {'name': 'Alice'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_submit_validation_error(self):
        form = Form.objects.create(title='With fields', tenant=self.tenant)
        FormField.objects.create(
            form=form,
            label='Code',
            field_type='text',
            required=True,
            config={'min_length': 3},
        )
        url = reverse('form-submit', kwargs={'pk': form.pk})
        res = self.client.post(url, {'data': {'Code': 'x'}}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('errors', res.data)
        res2 = self.client.post(url, {'data': {'Code': 'abc'}}, format='json')
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)
