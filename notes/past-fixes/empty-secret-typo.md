# A secret is empty in CI because the secret name is misspelled

**Error type:** secret
**Failing step:** Smoke test the model script
**Symptoms (exact log lines):**
- `MODEL_API_KEY: ` (the value is empty in the step's `env:` block; a set secret shows as `***`)
- `Set MODEL_ENDPOINT, MODEL_NAME and MODEL_API_KEY in .env (see .env.example).`
- `##[error]Process completed with exit code 1.`

**Cause:** The workflow references `secrets.MODEL_API_KY` (typo) instead of `secrets.MODEL_API_KEY`. GitHub does not fail on an unknown secret name; it silently passes an empty string, and the script then exits because the key is missing.

**Fix:** In the workflow YAML, correct the name to `${{ secrets.MODEL_API_KEY }}`, and check that the secret exists under Settings > Secrets and variables > Actions. Rule of thumb: an empty value next to a name containing KEY, TOKEN or SECRET in the `env:` block means a missing or misspelled secret.

**Seen in:** branch `fail/wrong-secret-name`, run 45846543670.
