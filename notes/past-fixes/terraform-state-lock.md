# Terraform fails with "Error acquiring the state lock"

**Error type:** config
**Failing step:** terraform plan / terraform apply
**Symptoms (exact log lines):**
- `Error: Error acquiring the state lock`
- `Error message: state blob is already locked` (azurerm backend)
- `Lock Info:` followed by `ID:`, `Operation: OperationTypeApply`, `Who:` and `Created:`
- `Terraform acquires a state lock to protect the state from being written by multiple users at the same time.`

**Cause:** Another Terraform run holds the lock on the state file, or a previous run was cancelled or crashed and never released it. With the azurerm backend the lock is a lease on the state blob in the storage account.

**Fix:**
1. Check `Who` and `Created` in the Lock Info. If another pipeline run is still active, wait for it.
2. Stop parallel runs: add a `concurrency:` group to the GitHub workflow (or an exclusive lock check in Azure DevOps) for each environment.
3. Only if you are sure no run is active: `terraform force-unlock <LOCK_ID>`, or break the lease on the blob in the storage account.

**Seen in:** common in shared pipelines; not yet in this repo (it uses local state).
