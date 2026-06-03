## Summary

Describe the change and its user or operator impact.

## Change Type

- [ ] Functional behaviour
- [ ] Tests or quality gates
- [ ] Documentation
- [ ] Docker or packaging
- [ ] CI or delivery pipeline
- [ ] Security or supply chain

## Risk Review

Data-loss or destructive-operation risk:

Reversibility or metadata risk:

Cross-platform risk:

Operational complexity introduced:

- [ ] Metadata-sensitivity impact reviewed
- [ ] Recovery/runbook impact reviewed
- [ ] `.leximask/` artefacts are not committed

## Validation

- [ ] `make test`
- [ ] `make coverage`
- [ ] `make compile`
- [ ] `make static`
- [ ] `make security`
- [ ] `make benchmark-smoke`
- [ ] `make package-smoke`
- [ ] `make docker-smoke`
- [ ] Additional manual validation is described below

Additional validation:

## Security Review

New dependency introduced:

Secret-handling impact:

Path-handling or filesystem-safety impact:

- [ ] Dependency vulnerability impact reviewed
- [ ] Secret-scanning impact reviewed
- [ ] SAST impact reviewed
- [ ] Container scan and SBOM impact reviewed where Docker or packaging changes

## Rollback and Recovery

Rollback path:

State or metadata cleanup required:

## Observability and Documentation

New logs or operator-facing errors:

Documentation updated:
