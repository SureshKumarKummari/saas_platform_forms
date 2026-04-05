import csv
import json

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET

from forms.models import Form


def _display_cell(val):
    if isinstance(val, list):
        return '; '.join(str(x) for x in val)
    return '' if val is None else str(val)


def _csv_cell(val):
    if isinstance(val, list):
        return '; '.join(str(x) for x in val)
    return '' if val is None else val


@login_required
@require_GET
def form_analytics(request, form_id):
    if not request.user.tenant_id:
        return redirect('signup')
    form = get_object_or_404(Form, id=form_id, tenant=request.user.tenant)
    qs = form.responses.all()
    total = qs.count()
    series = list(
        qs.annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(count=Count('id'))
        .order_by('day')
    )
    chart_labels = [row['day'].isoformat() if row['day'] else '' for row in series]
    chart_values = [row['count'] for row in series]
    return render(
        request,
        'form_analytics.html',
        {
            'form': form,
            'total': total,
            'chart_labels_json': json.dumps(chart_labels),
            'chart_values_json': json.dumps(chart_values),
        },
    )


@login_required
@require_GET
def form_export_csv(request, form_id):
    form = get_object_or_404(Form, id=form_id, tenant=request.user.tenant)
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="form-{form.id}-responses.csv"'
    writer = csv.writer(response)
    labels = [f.label for f in form.fields.all()]
    writer.writerow(['submitted_at'] + labels)
    for row in form.responses.order_by('created_at'):
        data = row.data or {}
        writer.writerow(
            [row.created_at.isoformat()]
            + [_csv_cell(data.get(lbl, '')) for lbl in labels],
        )
    return response


@login_required
@require_GET
def form_responses_list(request, form_id):
    if not request.user.tenant_id:
        return redirect('signup')
    form = get_object_or_404(Form, id=form_id, tenant=request.user.tenant)
    field_labels = [f.label for f in form.fields.all()]
    qs = form.responses.order_by('-created_at')
    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get('page'))
    rows = []
    for resp in page_obj:
        data = resp.data or {}
        rows.append(
            {
                'id': resp.pk,
                'submitted_at': resp.created_at,
                'cells': [_display_cell(data.get(lbl, '')) for lbl in field_labels],
            },
        )
    return render(
        request,
        'form_responses.html',
        {
            'form': form,
            'field_labels': field_labels,
            'page_obj': page_obj,
            'rows': rows,
        },
    )
