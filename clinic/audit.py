from .models import ActivityLog


def log_activity(user, action, instance, summary):
    ActivityLog.objects.create(
        actor=user if getattr(user, "is_authenticated", False) else None,
        action=action,
        object_type=instance._meta.model_name,
        object_id=str(instance.pk),
        summary=summary[:200],
    )
