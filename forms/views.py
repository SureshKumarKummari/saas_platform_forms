from django.contrib.auth.decorators import login_required
from django.db.models import Max
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from responses.models import Response
from workflows.engine import handle_submission

from .models import Form, FormField
from .validation import submission_value_for_storage, validate_field_submission


def _opt_int_post(post, name):
    v = (post.get(name) or '').strip()
    if not v:
        return None
    try:
        return int(v)
    except ValueError:
        return None


def _opt_float_post(post, name):
    v = (post.get(name) or '').strip()
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def build_field_config_from_post(post, field_type, prefix=''):
    cfg = {}
    choices_raw = (post.get(f'{prefix}choices') or '').strip()
    if choices_raw:
        cfg['choices'] = [ln.strip() for ln in choices_raw.splitlines() if ln.strip()]

    if field_type in ('text', 'textarea', 'email'):
        ml = _opt_int_post(post, f'{prefix}min_length')
        xl = _opt_int_post(post, f'{prefix}max_length')
        if ml is not None:
            cfg['min_length'] = ml
        if xl is not None:
            cfg['max_length'] = xl
        rx = (post.get(f'{prefix}regex') or '').strip()
        if rx:
            cfg['regex'] = rx
        rmsg = (post.get(f'{prefix}regex_message') or '').strip()
        if rmsg:
            cfg['regex_message'] = rmsg

    if field_type == 'number':
        mn = _opt_float_post(post, f'{prefix}num_min')
        mx = _opt_float_post(post, f'{prefix}num_max')
        if mn is not None:
            cfg['min'] = mn
        if mx is not None:
            cfg['max'] = mx
        if post.get(f'{prefix}integer_only') == 'on':
            cfg['integer_only'] = True

    if field_type == 'file':
        ext = (post.get(f'{prefix}allowed_extensions') or '').strip()
        if ext:
            cfg['allowed_extensions'] = ext
        ms = _opt_float_post(post, f'{prefix}max_file_size_mb')
        if ms is not None:
            cfg['max_file_size_mb'] = ms

    return cfg


@login_required
@require_http_methods(['GET', 'POST'])
def create_form(request):
    if not request.user.tenant_id:
        return redirect('signup')
    if request.method == 'POST':
        title = (request.POST.get('title') or '').strip()
        if title:
            Form.objects.create(title=title, tenant=request.user.tenant)
        return redirect('dashboard')
    return render(request, 'create_form.html')


@login_required
@require_http_methods(['GET', 'POST'])
def add_field(request, form_id):
    form = get_object_or_404(Form, id=form_id, tenant=request.user.tenant)
    error = None
    if request.method == 'POST':
        label = (request.POST.get('label') or '').strip()
        field_type = request.POST.get('type') or 'text'
        required = request.POST.get('required') == 'on'
        if not label:
            error = 'Label is required.'
        else:
            cfg = build_field_config_from_post(request.POST, field_type, '')
            if field_type in ('radio', 'select', 'checkbox_group'):
                if not cfg.get('choices'):
                    error = 'Add at least one option (one per line in Choices).'
            if error is None:
                agg = form.fields.aggregate(m=Max('order'))
                max_order = agg['m'] or 0
                FormField.objects.create(
                    form=form,
                    label=label,
                    field_type=field_type,
                    required=required,
                    order=max_order + 1,
                    config=cfg,
                )
                return redirect('dashboard')
    return render(request, 'add_field.html', {'form': form, 'error': error})


@login_required
@require_http_methods(['GET', 'POST'])
def form_builder(request, form_id):
    form = get_object_or_404(Form, id=form_id, tenant=request.user.tenant)
    response_count = form.responses.count()

    if request.method == 'POST':
        try:
            n = int(request.POST.get('field_count', '0'))
        except ValueError:
            n = 0
        errors = []
        pending = []
        for i in range(n):
            prefix = f'f{i}_'
            label = (request.POST.get(f'{prefix}label') or '').strip()
            if not label:
                continue
            field_type = request.POST.get(f'{prefix}type') or 'text'
            required = request.POST.get(f'{prefix}required') == 'on'
            cfg = build_field_config_from_post(request.POST, field_type, prefix)
            if field_type in ('radio', 'select', 'checkbox_group') and not cfg.get('choices'):
                errors.append(f'“{label}”: add choices (one option per line).')
                continue
            pending.append(
                {
                    'label': label,
                    'field_type': field_type,
                    'required': required,
                    'config': cfg,
                },
            )

        if errors:
            repop = []
            for i in range(n):
                prefix = f'f{i}_'
                label = (request.POST.get(f'{prefix}label') or '').strip()
                field_type = request.POST.get(f'{prefix}type') or 'text'
                required = request.POST.get(f'{prefix}required') == 'on'
                cfg = build_field_config_from_post(request.POST, field_type, prefix)
                repop.append(
                    {
                        'label': label,
                        'field_type': field_type,
                        'required': required,
                        'config': cfg,
                    },
                )
            return render(
                request,
                'form_builder.html',
                {
                    'form': form,
                    'response_count': response_count,
                    'initial_fields': repop,
                    'error': ' '.join(errors),
                },
            )

        FormField.objects.filter(form=form).delete()
        for order, row in enumerate(pending):
            FormField.objects.create(
                form=form,
                order=order,
                label=row['label'],
                field_type=row['field_type'],
                required=row['required'],
                config=row['config'],
            )
        return redirect('dashboard')

    initial = [
        {
            'label': f.label,
            'field_type': f.field_type,
            'required': f.required,
            'config': f.config or {},
        }
        for f in form.fields.all()
    ]
    return render(
        request,
        'form_builder.html',
        {
            'form': form,
            'response_count': response_count,
            'initial_fields': initial,
            'error': None,
        },
    )


@require_http_methods(['GET', 'POST'])
def public_form(request, public_id):
    form = get_object_or_404(Form, public_id=public_id)
    if request.method == 'POST':
        data = {}
        errors = []
        for field in form.fields.all():
            key = f'field_{field.id}'
            uploaded = request.FILES.get(key) if field.field_type == 'file' else None
            if field.field_type == 'checkbox_group':
                raw_list = request.POST.getlist(key)
                raw_scalar = None
            else:
                raw_list = None
                raw_scalar = request.POST.get(key)

            normalized, err = validate_field_submission(
                field,
                raw_scalar,
                raw_list,
                uploaded,
            )
            if err:
                errors.append(err)
                continue

            if field.field_type == 'file' and normalized not in ('', None) and hasattr(
                normalized,
                'read',
            ):
                from core.models import FileUpload

                fu = FileUpload.objects.create(
                    tenant=form.tenant,
                    file=normalized,
                )
                normalized = fu.file.url

            data[field.label] = submission_value_for_storage(field, normalized)

        if errors:
            return render(
                request,
                'public_form.html',
                {'form': form, 'errors': errors},
            )
        response = Response.objects.create(form=form, data=data)
        handle_submission(response)
        return render(request, 'public_form_thanks.html', {'form': form})
    return render(request, 'public_form.html', {'form': form})
