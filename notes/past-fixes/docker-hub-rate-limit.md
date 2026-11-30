# Docker pull fails with toomanyrequests (Docker Hub rate limit)

**Error type:** dependency
**Failing step:** docker build / docker pull / a job using a `container:` image
**Symptoms (exact log lines):**
- `toomanyrequests: You have reached your pull rate limit. You may increase the limit by authenticating and upgrading: https://www.docker.com/increase-rate-limit`
- `Error response from daemon: toomanyrequests`
- `ERROR: failed to solve: ... 429 Too Many Requests`

**Cause:** Anonymous pulls from Docker Hub are rate-limited per IP address. Shared CI runners share IPs, so the limit is hit even when your own job pulls only a few images.

**Fix:**
1. Log in before pulling: `docker/login-action` with a Docker Hub username and an access token stored as secrets (authenticated pulls get a higher limit).
2. Better for production: mirror the base images to your own registry (Azure Container Registry with `az acr import`, or GHCR) and pull from there.
3. Pin image tags so cached layers are reused.

**Seen in:** common on CI runners; not yet in this repo.
