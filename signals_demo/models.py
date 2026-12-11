from django.db import models


class DemoRecord(models.Model):
    name = models.CharField(max_length=100)


class SignalAudit(models.Model):
    record = models.OneToOneField(DemoRecord, on_delete=models.CASCADE)
    thread_id = models.BigIntegerField()
    inside_transaction = models.BooleanField()
