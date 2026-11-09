from django.contrib.auth.decorators import login_required, permission_required
from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .models import PrintJob


@never_cache
@login_required
@permission_required('clinic.view_printjob', raise_exception=True)
@require_GET
def print_notifications(request):
    jobs = PrintJob.objects.filter(status__in=[PrintJob.PENDING, PrintJob.FAILED])
    return JsonResponse({
        'count': jobs.count(),
        'items': [{
            'title': job.title,
            'floor': job.get_target_floor_display(),
            'status': job.get_status_display(),
            'created_at': timezone.localtime(job.created_at).isoformat(),
            'url': reverse('print_queue') + f'?floor={job.target_floor}&status={job.status}',
        } for job in jobs.order_by('-created_at', '-pk')[:8]],
    })
