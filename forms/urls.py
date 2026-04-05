from django.urls import path

from .views import add_field, create_form, form_builder, public_form

urlpatterns = [
    path('form/<uuid:public_id>/', public_form, name='public_form'),
    path('create-form/', create_form, name='create_form'),
    path('build-form/<int:form_id>/', form_builder, name='form_builder'),
    path('add-field/<int:form_id>/', add_field, name='add_field'),
]
