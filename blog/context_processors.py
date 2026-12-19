from django.conf import settings
from django.urls import Resolver404, resolve

from .models import Application, Module


def _is_routed(url):
    try:
        resolve(url)
    except Resolver404:
        return False
    return True


def add_active_apps_and_modules(request):
    # Only link to applications that have a URL route, so adding an Application in the admin before its
    # pages exist cannot put a dead link in the navigation.
    applications = [app for app in Application.objects.filter(active=True) if _is_routed(app.url)]
    for app in applications:
        app.is_current = request.path.startswith(app.url)
    modules = Module.objects.filter(active=True, application__in=applications)
    return {
        'applications': applications,
        'modules': modules,
        'ga_measurement_id': settings.GA_MEASUREMENT_ID,
    }
