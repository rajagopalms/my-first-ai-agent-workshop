# Job fails with "No space left on device" on the runner

**Error type:** config
**Failing step:** usually docker build, a large npm/pip install, or unzipping artifacts
**Symptoms (exact log lines):**
- `No space left on device`
- `System.IO.IOException: No space left on device`
- `failed to register layer: write ...: no space left on device`
- `You are running out of disk space. The runner will stop working when the machine runs out of disk space.`

**Cause:** GitHub-hosted runners have limited free disk (roughly 14 GB on standard Linux runners). Large Docker images, many build layers, or big caches and artifacts fill it. Self-hosted agents fill up over time if workspaces and Docker images are never cleaned.

**Fix:**
1. Free space at the start of the job, for example `sudo rm -rf /usr/share/dotnet /usr/local/lib/android /opt/ghc` and `docker system prune -af`.
2. Make the build smaller: multi-stage Dockerfiles, `.dockerignore`, smaller base images.
3. Self-hosted: add a scheduled cleanup, or use a runner with a bigger disk.

**Seen in:** common with Docker builds; not yet in this repo.
