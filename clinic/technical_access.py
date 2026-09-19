from functools import wraps
from time import time

from django.conf import settings
from django.contrib.auth.views import redirect_to_login
from django.core.signing import salted_hmac
from django.http import HttpResponseForbidden
from django.shortcuts import redirect
from django.urls import reverse

from .models import TechnicalAccessCredential


SESSION_VERSION_KEY = "technical_access_version"
SESSION_EXPIRES_KEY = "technical_access_expires"
SESSION_FAILURES_KEY = "technical_access_failures"
SESSION_LOCKED_UNTIL_KEY = "technical_access_locked_until"
ACCESS_SECONDS = 30 * 60
LOCK_SECONDS = 5 * 60
MAX_FAILURES = 5


def credential_version(credential):
    return salted_hmac("clinic.technical-access", credential.password_hash).hexdigest()


def clear_technical_unlock(session):
    for key in (SESSION_VERSION_KEY, SESSION_EXPIRES_KEY):
        session.pop(key, None)


def clear_technical_access(session):
    clear_technical_unlock(session)
    for key in (SESSION_FAILURES_KEY, SESSION_LOCKED_UNTIL_KEY):
        session.pop(key, None)


def unlock_technical_access(session, credential):
    session.cycle_key()
    session[SESSION_VERSION_KEY] = credential_version(credential)
    session[SESSION_EXPIRES_KEY] = int(time()) + ACCESS_SECONDS
    session.pop(SESSION_FAILURES_KEY, None)
    session.pop(SESSION_LOCKED_UNTIL_KEY, None)


def is_technical_access_unlocked(session, credential):
    if not credential:
        return False
    if int(session.get(SESSION_EXPIRES_KEY, 0)) <= int(time()):
        clear_technical_unlock(session)
        return False
    if session.get(SESSION_VERSION_KEY) != credential_version(credential):
        clear_technical_unlock(session)
        return False
    return True


def technical_access_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), settings.LOGIN_URL)
        if not request.user.has_perm("clinic.access_technical_dashboard"):
            return HttpResponseForbidden()
        credential = TechnicalAccessCredential.current()
        if not credential:
            if request.user.is_superuser:
                return redirect("technical_password")
            return HttpResponseForbidden("El acceso técnico todavía no está configurado.")
        if not is_technical_access_unlocked(request.session, credential):
            access_url = reverse("technical_access")
            return redirect(f"{access_url}?next={request.get_full_path()}")
        return view_func(request, *args, **kwargs)
    return wrapped
