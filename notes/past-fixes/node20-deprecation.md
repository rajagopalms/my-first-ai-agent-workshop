# Warning: Node.js 20 is deprecated (actions forced to run on Node.js 24)

**Error type:** config
**Failing step:** none; this is a warning annotation, not a failure
**Symptoms (exact log lines):**
- `Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/setup-python@v5.`
- Often near it, also harmless: `DeprecationWarning: The punycode module is deprecated.`

**Cause:** The workflow uses action versions built for Node.js 20. GitHub runners are moving to Node.js 24, so the actions still run but with a warning. It does not make a run fail. If a run failed, look for the real `##[error]` line elsewhere.

**Fix:** Bump the actions to their newest major versions in `.github/workflows/*.yml` (check each action's releases page for the version that targets Node.js 24), then confirm the warning is gone in the next run.

**Seen in:** this repo's CI, run 46276713682 (warning only; the run passed).
