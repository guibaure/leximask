# LexiMask Recovery Runbook

## 1. Scope

This runbook covers operator recovery for LexiMask `plan`, `apply`, and
`reverse` workflows. It focuses on interrupted operations, metadata drift,
missing state, corrupted sidecars, staging remnants, and Docker bind-mount
constraints.

It does not define a manual metadata repair procedure. Missing or corrupted
metadata must not be repaired heuristically.

## 2. Safety principles

- Review `.leximask/plan.txt` before running `apply`.
- Run on a disposable copy before using LexiMask on a high-value repository.
- Keep a known-good backup before `apply` or `reverse`.
- Treat `.leximask/` as operational state required for exact reversal.
- Do not edit sidecars, plans, or state files manually as a recovery strategy.
- Prefer restoring from a known-good backup when metadata is missing or
  corrupted.

## 3. Pre-run backup guidance

Before running `apply` on a repository that matters operationally:

- ensure the working tree is clean or intentionally captured;
- create a backup, snapshot, or disposable copy;
- store the mapping CSV separately from sensitive public outputs;
- review `.leximask/plan.txt`;
- confirm `.leximaskignore` covers unsupported artefacts that should pass
  through unchanged.

## 4. Normal recovery path

The normal recovery path after a successful `apply` is:

```bash
leximask reverse --input <path to repository>
```

`reverse` validates transformed files, sidecars, state, and ignore-rule drift
before restoration. If validation fails, stop and use the relevant section below.

## 5. Interrupted `plan`

`plan` is non-mutating except for writing `.leximask/plan.json` and
`.leximask/plan.txt`.

If `plan` is interrupted:

- delete incomplete `.leximask/plan.json` or `.leximask/plan.txt` if present;
- rerun `plan`;
- do not run `apply` until a complete plan report has been reviewed.

## 6. Interrupted `apply`

`apply` must be attempted only after reviewing the saved plan.

If `apply` is interrupted:

- do not rerun `apply` blindly;
- inspect whether the original repository path still exists;
- inspect whether `.leximask/state.json` exists;
- if the transformed tree appears complete and state exists, run `reverse` only
  if validation passes;
- if repository state is ambiguous, restore from the pre-run backup.

LexiMask uses staging and atomic replacement, but operator recovery should still
assume interruption near the replacement boundary is high risk.

## 7. Interrupted `reverse`

If `reverse` is interrupted:

- do not edit sidecars or state files;
- inspect whether `.leximask/state.json` still exists;
- inspect whether the repository is still transformed or already restored;
- rerun `reverse` only if the transformed state and metadata still validate;
- restore from backup if state is ambiguous or metadata is missing.

## 8. Missing `.leximask/plan.json`

`apply` requires the saved plan. If `.leximask/plan.json` is missing:

- rerun `plan` from the current source repository state;
- review the newly generated `.leximask/plan.txt`;
- run `apply` only if the new plan is acceptable.

Do not reconstruct `plan.json` manually.

## 9. Missing `.leximask/state.json`

`reverse` requires `.leximask/state.json`. If it is missing:

- do not attempt heuristic reverse replacement;
- do not recreate the file manually;
- restore from a known-good backup or source control state.

## 10. Missing or corrupted sidecars

Sidecars contain the original text fragments and transformed offsets required for
exact reversal. If a sidecar is missing or corrupted:

- `reverse` must fail;
- do not repair the sidecar by hand;
- restore from a known-good backup or rerun the full workflow on a clean copy.

## 11. Digest drift before `apply`

`apply` must abort if planned source files have drifted after `plan`.

If this happens:

- review the external source changes;
- rerun `plan`;
- review the updated plan report;
- run `apply` only after the new plan is accepted.

## 12. Digest drift before `reverse`

`reverse` must abort if transformed files, sidecars, or state have drifted.

If this happens:

- identify whether transformed files were edited after `apply`;
- preserve the drifted tree for investigation if needed;
- restore from backup when exact reversal can no longer be validated.

## 13. `.leximaskignore` drift

LexiMask records `.leximaskignore` state. If `.leximaskignore` changes after
planning or apply:

- rerun `plan` before `apply`;
- restore the expected `.leximaskignore` before `reverse`, or restore from
  backup if the expected ignore state is not known.

## 14. Staging or temporary directory remnants

LexiMask stages atomic operations in a temporary sibling directory relative to
the input repository. If staging remnants remain:

- do not assume they are authoritative;
- compare timestamps and operation logs;
- preserve them if incident analysis is needed;
- remove them only after confirming the real repository path is valid or after
  restoring from backup.

## 15. Docker bind-mount recovery considerations

Docker runs require a writable parent directory because LexiMask creates a
temporary sibling directory for atomic operations.

When using Docker:

- mount the parent directory containing the target repository;
- run as a user that can write to the mounted parent;
- avoid mounting only the repository leaf as read-only;
- keep backups on the host, not inside the disposable container.

## 16. Escalation checklist

Escalate before further mutation if any of the following is true:

- `.leximask/state.json` is missing after `apply`;
- sidecars are missing or corrupted;
- source or transformed digests drift unexpectedly;
- the repository path and staging path both contain plausible current state;
- Docker ownership prevents normal cleanup;
- the repository contains high-value or regulated data.
