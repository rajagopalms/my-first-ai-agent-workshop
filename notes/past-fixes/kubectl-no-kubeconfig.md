# kubectl fails with "connection to the server localhost:8080 was refused" (no kubeconfig on the runner)

**Error type:** config
**Failing step:** Run kubectl get pods (any kubectl or helm step)
**Symptoms (exact log lines):**
- `The connection to the server localhost:8080 was refused - did you specify the right host or port?`
- `"Couldn't get current server API group list" err="Get \"http://localhost:8080/api?timeout=32s\": dial tcp [::1]:8080: connect: connection refused"`
- `memcache.go:381] "Couldn't get current server API group list"`

**Cause:** kubectl has no kubeconfig on the runner, so it falls back to its built-in default server, `localhost:8080`. Nothing listens there on a GitHub-hosted runner. The real cluster may be perfectly fine: kubectl never tried to reach it. `localhost:8080` in the error is the giveaway. A real cluster problem would show the cluster's own address (for example `*.azmk8s.io:443`) or an auth error.

**Fix:** Add a login step before the first kubectl step so kubectl gets a kubeconfig:
```yaml
- uses: azure/login@v2
  with:
    client-id: ${{ vars.AZURE_CLIENT_ID }}
    tenant-id: ${{ vars.AZURE_TENANT_ID }}
    subscription-id: ${{ vars.AZURE_SUBSCRIPTION_ID }}
- uses: azure/aks-set-context@v4
  with:
    resource-group: <resource-group>
    cluster-name: <aks-cluster>
- run: kubectl get pods
```
Or run `az aks get-credentials -g <resource-group> -n <aks-cluster>` after `azure/login`. The job needs `id-token: write` for OIDC login. Don't restart or debug the cluster first: check whether the job ever set a kubeconfig.

**Seen in:** branch `fail/unknown-error`, runs 46564736633 and 47467866771 (step "Check cluster pods").
