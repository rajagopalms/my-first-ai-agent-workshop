# npm install fails with ETIMEDOUT (network timeout to the registry)

**Error type:** dependency
**Failing step:** npm ci / npm install
**Symptoms (exact log lines):**
- `npm ERR! code ETIMEDOUT`
- `npm ERR! network request to https://registry.npmjs.org/<package> failed, reason: connect ETIMEDOUT`
- `npm error code ETIMEDOUT` (npm 10+ prints `npm error` instead of `npm ERR!`)
- `npm ERR! network This is a problem related to network connectivity.`

**Cause:** The runner could not reach the npm registry in time. Usually a short registry or network outage, a corporate proxy or firewall blocking `registry.npmjs.org`, or a wrong `registry=` in `.npmrc` pointing at an unreachable private feed. The code itself is fine.

**Fix:**
1. Re-run the job once; most timeouts are transient.
2. If it repeats, check `.npmrc` and the proxy settings (`npm config get registry`, `HTTPS_PROXY`) for the runner.
3. Make installs more robust: `npm config set fetch-retries 5` and `fetch-retry-maxtimeout 120000`, and cache dependencies with `actions/setup-node` (`cache: npm`).
4. On self-hosted or Azure DevOps agents behind a firewall, use an Azure Artifacts feed with npmjs as an upstream source.

**Seen in:** common on CI runners; not yet in this repo.
