from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from forms.models import Form


@login_required
def dashboard(request):
    if not request.user.tenant_id:
        return redirect('signup')
    forms = Form.objects.filter(tenant=request.user.tenant).order_by('-created_at')
    return render(request, 'dashboard.html', {'forms': forms})


@require_http_methods(['GET', 'POST'])
def signup(request):
    from django.contrib.auth import get_user_model
    from tenants.models import Tenant

    User = get_user_model()
    if request.user.is_authenticated:
        return redirect('dashboard')
    error = None
    if request.method == 'POST':
        username = (request.POST.get('username') or '').strip()
        password = request.POST.get('password') or ''
        tenant_name = (request.POST.get('tenant_name') or 'My organization').strip()
        if not username or not password:
            error = 'Username and password are required.'
        elif User.objects.filter(username=username).exists():
            error = 'That username is already taken.'
        else:
            user = User.objects.create_user(
                username=username,
                password=password,
                role='owner',
            )
            tenant = Tenant.objects.create(name=tenant_name, owner=user)
            user.tenant = tenant
            user.save(update_fields=['tenant'])
            login(request, user)
            return redirect('dashboard')
    return render(request, 'signup.html', {'error': error})


@require_http_methods(['GET', 'POST'])
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    error = None
    if request.method == 'POST':
        username = (request.POST.get('username') or '').strip()
        password = request.POST.get('password') or ''
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
        error = 'Invalid username or password.'
    return render(request, 'login.html', {'error': error})


def logout_view(request):
    logout(request)
    return redirect('login')
