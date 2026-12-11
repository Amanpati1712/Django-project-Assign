# Django signal behavior demo

This project uses Django 5.2.20 and SQLite to demonstrate when signal receivers
run, which thread a synchronous receiver uses, and how its database writes
interact with transactions.

## Setup and run

On Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py test
```

## Answers

### 1. Are signals synchronous by default?

Yes. A normal synchronous receiver runs inline as the signal is sent; the
caller does not resume until the receiver finishes. In this project,
`DemoRecord.save()` invokes `post_save`, and the receiver sets
`record.signal_observed` before `save()` returns:

```python
record = DemoRecord(name="sync proof")
assert not hasattr(record, "signal_observed")
record.save()
assert record.signal_observed  # receiver already ran before save() returned
```

Django also supports `async def` receivers. Those are adapted and awaited by
signal dispatch rather than being launched as fire-and-forget background work.
So the dispatch call still waits for receiver completion.

### 2. Does a signal run in the caller's thread?

A synchronous receiver runs in the thread that sent the signal. The receiver
records `threading.get_ident()` and the test compares it with the caller's
thread ID:

```python
caller_thread_id = get_ident()
record = DemoRecord.objects.create(name="thread proof")
assert record.signal_thread_id == caller_thread_id
```

An `async def` receiver is a caveat: Django adapts it to run asynchronously,
which may involve a different thread when the signal is sent from synchronous
code. The caller still waits for it to finish.

### 3. Does a signal use the caller's database transaction?

Django does not create a transaction just for a signal. A receiver runs in the
database transaction context that exists when dispatch occurs. When the caller
uses `transaction.atomic()`, the receiver's database write joins that
transaction: the test raises after the signal and verifies that both the
original row and the receiver-created audit row were rolled back.

```python
try:
    with transaction.atomic():
        record = DemoRecord.objects.create(name="transaction proof")
        audit = SignalAudit.objects.get(record=record)
        assert record.signal_in_atomic_block
        raise RuntimeError("roll back caller transaction")
except RuntimeError:
    pass

assert not DemoRecord.objects.filter(name="transaction proof").exists()
assert not SignalAudit.objects.filter(record__name="transaction proof").exists()
```

Without a caller-created `atomic()` block, Django's default autocommit mode
applies; the signal does not make the save and its own database writes one
shared transaction. `transaction.on_commit()` is a separate mechanism for
deferring work until a transaction commits.
