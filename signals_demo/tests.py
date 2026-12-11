from threading import get_ident

from django.db import transaction
from django.test import TransactionTestCase

from .models import DemoRecord, SignalAudit


class SignalBehaviorTests(TransactionTestCase):
    def test_receiver_finishes_before_save_returns(self):
        record = DemoRecord(name='sync proof')

        self.assertFalse(hasattr(record, 'signal_observed'))
        record.save()

        self.assertTrue(record.signal_observed)
        self.assertTrue(SignalAudit.objects.filter(record=record).exists())

    def test_sync_receiver_runs_in_calling_thread(self):
        caller_thread_id = get_ident()
        record = DemoRecord.objects.create(name='thread proof')

        self.assertEqual(record.signal_thread_id, caller_thread_id)
        audit = SignalAudit.objects.get(record=record)
        self.assertEqual(audit.thread_id, caller_thread_id)

    def test_receiver_database_write_joins_callers_atomic_transaction(self):
        with self.assertRaisesRegex(RuntimeError, 'roll back caller transaction'):
            with transaction.atomic():
                record = DemoRecord.objects.create(name='transaction proof')
                audit = SignalAudit.objects.get(record=record)

                self.assertTrue(record.signal_in_atomic_block)
                self.assertTrue(audit.inside_transaction)
                raise RuntimeError('roll back caller transaction')

        self.assertFalse(DemoRecord.objects.filter(name='transaction proof').exists())
        self.assertFalse(SignalAudit.objects.filter(record__name='transaction proof').exists())

    def test_without_atomic_block_receiver_does_not_create_one(self):
        record = DemoRecord.objects.create(name='autocommit proof')

        self.assertFalse(record.signal_in_atomic_block)
        self.assertFalse(SignalAudit.objects.get(record=record).inside_transaction)
