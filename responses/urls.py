from django.urls import path

from . import views

urlpatterns = [
    path(
        'forms/<int:form_id>/responses/',
        views.form_responses_list,
        name='form_responses',
    ),
    path(
        'forms/<int:form_id>/analytics/',
        views.form_analytics,
        name='form_analytics',
    ),
    path(
        'forms/<int:form_id>/export.csv',
        views.form_export_csv,
        name='form_export_csv',
    ),
]
