# azure/login fails in CI (OIDC federated credential problems)

**Error type:** secret
**Failing step:** Run azure/login
**Symptoms (exact log lines):**
- `AADSTS700213: No matching federated identity record found for presented assertion subject 'repo:<org>/<repo>:ref:refs/heads/<branch>'.`
- `AADSTS70021: No matching federated identity record found for presented assertion.`
- `Error: Please make sure to give write permissions to id-token in the workflow.`
- `Unable to get ACTIONS_ID_TOKEN_REQUEST_URL env variable`
- `AADSTS700016: Application with identifier '<client-id>' was not found in the directory '<tenant>'.`
- Legacy secret-based login: `AADSTS7000222: The provided client secret keys for app '<app-id>' are expired.`

**Cause:** Our pipelines log in with OIDC (federated credentials, no client secret). The login fails when:
1. **Subject mismatch:** the federated credential on the app registration does not match where the workflow runs. Each trigger has its own subject: a branch (`ref:refs/heads/main`), a pull request (`pull_request`), an environment (`environment:prod`) or a tag.
2. **Missing permission:** the workflow does not have `id-token: write`, so GitHub never issues the OIDC token.
3. **Wrong IDs:** `client-id` or `tenant-id` in the workflow (or the variables they come from) point to the wrong app or tenant.

**Fix:**
1. Subject mismatch: copy the subject from the error and add a federated credential with exactly that subject on the app registration (Entra ID > App registrations > Certificates & secrets > Federated credentials). Using a GitHub `environment:` in the job gives one stable subject per environment.
2. Missing permission: add to the workflow or job:
   ```yaml
   permissions:
     id-token: write
     contents: read
   ```
3. Wrong IDs: check `client-id`, `tenant-id` and `subscription-id` passed to `azure/login` against the app registration's Overview page.
4. If login succeeds but later steps fail with `AuthorizationFailed`, OIDC is fine: the service principal is missing an RBAC role on the subscription or resource group.

**Seen in:** common in Azure pipelines using OIDC; not yet in this repo.
