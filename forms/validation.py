import re

from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator


def _normalize_extensions(exts):
    if not exts:
        return []
    if isinstance(exts, str):
        parts = [p.strip().lower() for p in exts.replace(',', ' ').split() if p.strip()]
    else:
        parts = [str(p).strip().lower() for p in exts if str(p).strip()]
    out = []
    for p in parts:
        if not p.startswith('.'):
            p = '.' + p
        out.append(p)
    return out


def _config(field):
    return field.config if isinstance(field.config, dict) else {}


def validate_field_submission(field, raw_scalar, raw_list, uploaded_file):
    """
    raw_scalar: str from POST.get (or None)
    raw_list: list from POST.getlist for multi-value fields
    uploaded_file: UploadedFile or None
    Returns (normalized_value, None) or (None, error_message).
    """
    cfg = _config(field)
    ft = field.field_type
    required = field.required

    if ft == 'checkbox':
        checked = raw_scalar in ('on', 'true', '1', 'yes')
        if required and not checked:
            return None, f'{field.label}: this box must be checked.'
        return ('yes' if checked else 'no'), None

    if ft == 'checkbox_group':
        values = [v.strip() for v in (raw_list or []) if v and str(v).strip()]
        choices = cfg.get('choices') or []
        if not isinstance(choices, list):
            choices = []
        choices = [str(c) for c in choices]
        if required and not values:
            return None, f'{field.label}: select at least one option.'
        invalid = [v for v in values if v not in choices]
        if invalid:
            return None, f'{field.label}: invalid option selected.'
        return values, None

    if ft in ('radio', 'select'):
        val = (raw_scalar or '').strip()
        choices = cfg.get('choices') or []
        if not isinstance(choices, list):
            choices = []
        choices = [str(c) for c in choices]
        if not choices:
            return None, f'{field.label}: no options configured.'
        if required and not val:
            return None, f'{field.label}: please choose an option.'
        if val and val not in choices:
            return None, f'{field.label}: invalid selection.'
        return val, None

    if ft == 'file':
        if uploaded_file:
            name = getattr(uploaded_file, 'name', '') or ''
            exts = _normalize_extensions(cfg.get('allowed_extensions', []))
            if exts:
                lower = name.lower()
                if not any(lower.endswith(e) for e in exts):
                    return None, (
                        f'{field.label}: file type not allowed. '
                        f'Allowed: {", ".join(exts)}'
                    )
            max_mb = cfg.get('max_file_size_mb')
            if max_mb is not None:
                try:
                    max_bytes = float(max_mb) * 1024 * 1024
                    if uploaded_file.size > max_bytes:
                        return None, (
                            f'{field.label}: file too large (max {max_mb} MB).'
                        )
                except (TypeError, ValueError):
                    pass
            return uploaded_file, None
        if required:
            return None, f'{field.label}: a file is required.'
        return '', None

    if ft == 'number':
        val = (raw_scalar or '').strip()
        if not val:
            if required:
                return None, f'{field.label}: this field is required.'
            return '', None
        try:
            num = float(val)
            if cfg.get('integer_only'):
                if not float(num).is_integer():
                    return None, f'{field.label}: must be a whole number.'
                num = int(num)
            min_v = cfg.get('min')
            max_v = cfg.get('max')
            if min_v is not None and num < float(min_v):
                return None, f'{field.label}: must be at least {min_v}.'
            if max_v is not None and num > float(max_v):
                return None, f'{field.label}: must be at most {max_v}.'
        except ValueError:
            return None, f'{field.label}: enter a valid number.'
        return val, None

    if ft == 'email':
        val = (raw_scalar or '').strip()
        if not val:
            if required:
                return None, f'{field.label}: this field is required.'
            return '', None
        try:
            EmailValidator()(val)
        except ValidationError:
            return None, f'{field.label}: enter a valid email address.'
        return val, None

    # text, textarea, default
    val = (raw_scalar or '').strip() if raw_scalar is not None else ''
    if ft == 'textarea':
        val = (raw_scalar or '') if raw_scalar is not None else ''
        val = val.strip() if isinstance(val, str) else str(val)

    if not val:
        if required:
            return None, f'{field.label}: this field is required.'
        return '', None

    min_len = cfg.get('min_length')
    max_len = cfg.get('max_length')
    if min_len is not None:
        try:
            if len(val) < int(min_len):
                return None, f'{field.label}: at least {min_len} characters required.'
        except (TypeError, ValueError):
            pass
    if max_len is not None:
        try:
            if len(val) > int(max_len):
                return None, f'{field.label}: at most {max_len} characters allowed.'
        except (TypeError, ValueError):
            pass

    pattern = (cfg.get('regex') or '').strip()
    if pattern:
        try:
            if not re.search(pattern, val):
                msg = (cfg.get('regex_message') or 'Value does not match the required pattern.')
                return None, f'{field.label}: {msg}'
        except re.error:
            return None, f'{field.label}: invalid validation pattern (contact form owner).'

    return val, None


def submission_value_for_storage(field, validated):
    """Turn validated Python value into JSON-serializable storage."""
    if field.field_type == 'checkbox_group' and isinstance(validated, list):
        return validated
    return validated


def validate_api_submission(form, data_by_label):
    """
    Validate a JSON/object payload keyed by field label (same keys as stored in Response.data).
    File fields cannot be satisfied via JSON; required file fields produce an error.
    """
    errors = []
    cleaned = {}
    if not isinstance(data_by_label, dict):
        data_by_label = {}

    for field in form.fields.all():
        lbl = field.label
        if field.field_type == 'file':
            if field.required:
                errors.append(
                    f'{lbl}: file uploads are only supported on the public HTML form for now.',
                )
            else:
                cleaned[lbl] = ''
            continue

        raw_val = data_by_label.get(lbl, None)

        if field.field_type == 'checkbox_group':
            if raw_val is None:
                raw_list = []
            elif isinstance(raw_val, list):
                raw_list = [str(x).strip() for x in raw_val]
            else:
                raw_list = [str(raw_val).strip()] if str(raw_val).strip() else []
            val, err = validate_field_submission(field, None, raw_list, None)
        elif field.field_type == 'checkbox':
            rs = ''
            if raw_val in (True, 'true', '1', 'yes', 'on', 'On'):
                rs = 'on'
            val, err = validate_field_submission(field, rs, None, None)
        else:
            if raw_val is None:
                rs = ''
            elif isinstance(raw_val, (dict, list)):
                rs = str(raw_val)
            else:
                rs = str(raw_val).strip()
            val, err = validate_field_submission(field, rs, None, None)

        if err:
            errors.append(err)
        else:
            cleaned[lbl] = submission_value_for_storage(field, val)

    return cleaned, errors
