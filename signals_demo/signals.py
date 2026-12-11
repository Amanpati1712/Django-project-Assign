from threading import get_ident

from django.db import connection
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import DemoRecord, SignalAudit


@receiver(post_save, sender=DemoRecord, dispatch_uid='signals_demo.audit_demo_record')
def record_signal_execution(sender, instance, created, **kwargs):
    instance.signal_observed = True
    instance.signal_thread_id = get_ident()
    instance.signal_in_atomic_block = connection.in_atomic_block

    if created:
        SignalAudit.objects.create(
            record=instance,
            thread_id=instance.signal_thread_id,
            inside_transaction=instance.signal_in_atomic_block,
        )
