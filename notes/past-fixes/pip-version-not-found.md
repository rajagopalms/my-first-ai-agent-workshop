# pip cannot install a pinned package version that does not exist

**Error type:** dependency
**Failing step:** Run pip install -r requirements.txt
**Symptoms (exact log lines):**
- `ERROR: Could not find a version that satisfies the requirement python-dotenv==99.0.0 (from versions: 0.1.0, ... 1.2.4)`
- `ERROR: No matching distribution found for python-dotenv==99.0.0`

**Cause:** `requirements.txt` pins a version that is not published on PyPI (a typo or a made-up version). pip lists the versions that do exist in brackets.

**Fix:** In `requirements.txt`, change the pin to a version from the list pip printed, for example `python-dotenv==1.2.4`, or use a range such as `python-dotenv>=1.0`. Test locally with `python -m pip install -r requirements.txt`.

**Seen in:** branch `fail/missing-package-version`, run 45846544351.
