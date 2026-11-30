# setup-python cannot find the requested Python version

**Error type:** config
**Failing step:** Run actions/setup-python@v5
**Symptoms (exact log lines):**
- `Version 3.31 was not found in the local cache`
- `##[error]The version '3.31' with architecture 'x64' was not found for Ubuntu 26.04.`

**Cause:** The workflow asks for a Python version that does not exist (3.31 is a typo for 3.13 or 3.12). It is not a package problem; the version is set in the workflow YAML.

**Fix:** In `.github/workflows/*.yml`, set `python-version` on the `actions/setup-python` step to a real version such as `"3.12"` or `"3.13"`. Quote it: unquoted `3.10` is read by YAML as the number 3.1.

**Not the cause:** the nearby `DeprecationWarning: The punycode module is deprecated` line is a harmless Node.js warning from the action itself.

**Seen in:** branch `fail/wrong-python-version`, run 45846543982.
