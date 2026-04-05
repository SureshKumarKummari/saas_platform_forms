from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response as DRFResponse

from forms.models import Form
from forms.validation import validate_api_submission
from responses.models import Response
from workflows.engine import handle_submission

from .permissions import HasTenant
from .serializers import (
    FormCreateSerializer,
    FormSerializer,
    ResponseSerializer,
)


class FormViewSet(viewsets.ModelViewSet):
    queryset = Form.objects.all()

    def get_permissions(self):
        if self.action == 'submit':
            return [AllowAny()]
        return [IsAuthenticated(), HasTenant()]

    def get_serializer_class(self):
        if self.action == 'create':
            return FormCreateSerializer
        return FormSerializer

    def get_queryset(self):
        if self.action == 'submit':
            return Form.objects.all()
        return Form.objects.filter(tenant=self.request.user.tenant).order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.user.tenant)

    @action(detail=True, methods=['post'], url_path='submit')
    def submit(self, request, pk=None):
        form = get_object_or_404(Form, pk=pk)
        body = request.data if isinstance(request.data, dict) else {}
        inner = body.get('data', body)
        if not isinstance(inner, dict):
            inner = {}
        cleaned, errors = validate_api_submission(form, inner)
        if errors:
            return DRFResponse({'errors': errors}, status=status.HTTP_400_BAD_REQUEST)
        response = Response.objects.create(form=form, data=cleaned)
        handle_submission(response)
        return DRFResponse(
            ResponseSerializer(response).data,
            status=status.HTTP_201_CREATED,
        )


class ResponseViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ResponseSerializer
    permission_classes = [IsAuthenticated, HasTenant]

    def get_queryset(self):
        return Response.objects.filter(form__tenant=self.request.user.tenant).order_by(
            '-created_at'
        )
