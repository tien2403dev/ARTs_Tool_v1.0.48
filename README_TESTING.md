# ARTs Automation Test Suite

## Run

```bash
pip install -r requirements-test.txt
pytest
```

## Run with coverage

```bash
pytest --cov=services --cov=tasks --cov=ui --cov=workers --cov-report=term-missing
```

## Meaning of current result

Expected current result:

```text
56 passed, 2 xfailed
```

The 2 `xfailed` tests document current known bugs in `services/import_service.py`:

1. `load_log_date()` crashes when no log file is found for the selected date.
2. `load_log_date()` crashes when all `FUNCTION=SLOT_END` lines are malformed and no valid rows are parsed.

After fixing those bugs, remove `@pytest.mark.xfail` from the two tests in `tests/test_import_service_extended.py` so they become normal regression tests.

## Covered modules

- SQLite import and summary logic
- Date/delete/database master tables
- Slot table/chart data calculation
- Mail sender/receiver/template/history logic
- Alarm mail HTML generation
- Mail service login/send behavior with mocked network
- Auto-send scheduler flow with mocked database/mail service
- Import log parsing and file discovery
- Table model smoke tests
