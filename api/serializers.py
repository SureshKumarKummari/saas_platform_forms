from rest_framework import serializers

from forms.models import Form, FormField
from responses.models import Response


class FormFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = FormField
        fields = ('id', 'field_type', 'label', 'required', 'order', 'config')


class FormSerializer(serializers.ModelSerializer):
    fields = FormFieldSerializer(many=True, read_only=True)

    class Meta:
        model = Form
        fields = ('id', 'title', 'public_id', 'created_at', 'fields')
        read_only_fields = ('public_id', 'created_at', 'fields')


class FormCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Form
        fields = ('title',)


class ResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Response
        fields = ('id', 'form', 'data', 'created_at')
        read_only_fields = ('id', 'created_at')
