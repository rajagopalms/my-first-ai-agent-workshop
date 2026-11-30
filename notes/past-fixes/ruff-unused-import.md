# Ruff fails on an unused import (F401)

**Error type:** lint
**Failing step:** Run ruff check .
**Symptoms (exact log lines):**
- ``F401 [*] `json` imported but unused``
- `--> day01/hello_model.py:12:8`
- `Found 1 error.`

**Cause:** A module is imported but never used in the file. Ruff treats this as an error, so the lint step exits with code 1 before any tests run.

**Fix:** Delete the unused import line in the file and line number Ruff reports. Locally, `python -m ruff check . --fix` removes it automatically (the `[*]` means it is auto-fixable). Don't silence it with `# noqa` unless the import is really needed.

**Seen in:** branch `fail/lint-unused-import`, run 45846543166.
