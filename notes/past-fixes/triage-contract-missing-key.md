# Triage tests fail with "missing key: error_type" after a prompt edit

**Error type:** test
**Failing step:** Run python -m pytest -v
**Symptoms (exact log lines):**
- `E       AssertionError: invalid JSON shape: ['missing key: error_type', 'unexpected key: category', 'bad error_type: None']`
- `tests/test_triage.py::test_triage[lint-unused-import-lint-step_words0] FAILED` (all 5 cases fail)

**Cause:** The JSON key `error_type` was renamed to `category` in `prompts/triage_system.md`. The model followed the new prompt, but `validate()` in `day03/triage.py` and the tests still expect `error_type`. The prompt and the code are a contract and must change together.

**Fix:** Revert the key name in `prompts/triage_system.md` to `error_type`. If the rename is wanted, change `REQUIRED_KEYS` in `day03/triage.py` and the tests in the same commit.

**Seen in:** branch `fail/broken-prompt` (PR #1), run 46106667384.
