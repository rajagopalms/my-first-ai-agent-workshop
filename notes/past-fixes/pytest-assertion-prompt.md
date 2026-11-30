# pytest fails because the system prompt no longer asks for JSON

**Error type:** test
**Failing step:** Run pytest -q
**Symptoms (exact log lines):**
- `E       AssertionError: the system prompt must ask for JSON output`
- `FAILED tests/test_prompt.py::test_system_prompt_asks_for_json - AssertionError: the system prompt must ask for JSON output`
- `assert 'JSON' in 'You are a helpful assistant for a DevOps engineer. ...'`

**Cause:** A test checks that `SYSTEM_PROMPT` contains the word "JSON". The prompt was changed to a plain assistant prompt, so the assertion failed. The code change broke a rule the test protects.

**Fix:** Decide which is right. If the JSON requirement still holds, put "JSON" back in `SYSTEM_PROMPT` in `day01/hello_model.py`. If the requirement changed on purpose, update the test in `tests/test_prompt.py` in the same commit. Run `python -m pytest -q` locally first.

**Seen in:** branch `fail/failing-test`, run 45847889567.
