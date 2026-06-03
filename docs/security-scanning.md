# LexiMask Security Scanning Guide

## 1. Scope

This guide defines security scanning for LexiMask as a local filesystem-mutating
Python CLI. The current scope covers source code, Python development
dependencies, repository secrets, Docker images, generated SBOM artefacts, and
metadata leakage risks. It does not cover a hosted service, database,
authentication layer, or network API because those surfaces are not present.

## 2. Threat model

LexiMask's highest-risk behaviours are destructive repository rewriting,
sidecar-dependent reversal, path handling, metadata exposure, and supply-chain
execution through developer and CI dependencies. Security checks must therefore
look for:

- unsafe path handling or subprocess usage in source code;
- vulnerable Python packages used by development and CI gates;
- committed secrets or accidental `.leximask/` metadata publication;
- high or critical vulnerabilities in the Docker base image;
- metadata leakage in logs, tests, documentation, or CI artefacts.

## 3. Local security commands

Run Python security checks locally with:

```bash
make security
```

This executes:

- `make security-sast`: Bandit over `src/leximask`;
- `make security-deps`: `pip-audit` over a temporary isolated virtual
  environment created from this repository's declared development dependencies.

`make security-deps` requires outbound network access so `pip` can resolve and
install the isolated audit environment and `pip-audit` can query vulnerability
advisories.

If Docker and Trivy are available, scan the local image with:

```bash
make docker-build
make container-scan
```

## 4. CI security workflows

`.github/workflows/security.yml` runs on pull requests, pushes to normal
development branch prefixes, pushes to `main`, and a weekly scheduled run. It
performs:

- Python SAST and dependency audit through `make security`;
- Gitleaks secret scanning;
- CodeQL Python analysis;
- Trivy Docker image vulnerability scanning;
- SBOM generation and upload as a CI artefact.

## 5. Dependency vulnerability policy

`pip-audit` findings must be triaged before release. Critical findings block
release unless a documented exception exists. High findings should block release
when they affect installed tooling used in CI, packaging, or runtime execution.
Low and medium findings require a recorded decision and planned update.

Success means `make security` exits successfully in CI and locally for the
development environment used to release LexiMask.

## 6. Secret-scanning policy

No credentials, API tokens, private keys, or sensitive `.leximask/` metadata may
be committed. A Gitleaks finding blocks the pull request until the secret is
removed and, if real, rotated. False positives require an explicit documented
exception in the pull request.

## 7. SAST policy

Bandit and CodeQL findings involving path traversal, unsafe temporary-file use,
unsafe subprocess construction, archive extraction, or metadata leakage are
release blockers until fixed or explicitly accepted with a narrow justification.
Broad rule suppression is not allowed. If an exception is necessary, document
the finding identifier, file, risk, reason for acceptance, and compensating
control.

## 8. Container-scanning policy

CI builds `leximask:local` and scans it with Trivy for high and critical
vulnerabilities. High and critical fixed findings block release. Unfixed base
image findings require triage and should trigger a base-image refresh review.

The Dockerfile currently uses `python:3.12-slim`. Future digest pinning should
only be introduced with a documented refresh process, otherwise pinning can
create stale-image risk.

## 9. SBOM generation and retention

The security workflow generates `leximask.spdx.json` and uploads it as a CI
artefact. Release candidates should retain the SBOM with the corresponding
commit, Docker image reference, and package artefact so dependency contents can
be audited later.

## 10. Exception process

Security exceptions must be narrow, documented, and time-bound. Each exception
must record:

- affected tool and finding identifier;
- affected file, package, or image layer;
- severity and exploitability assessment;
- why fixing immediately is not practical;
- compensating control;
- owner and review date.

Exceptions must not be used to bypass leaked secrets, known unsafe path handling,
or metadata exposure in released artefacts.

## 11. Release-blocking findings

The release must be blocked by:

- a leaked secret;
- critical dependency vulnerability without a documented exception;
- high or critical container finding without a documented exception;
- unsafe path-handling SAST finding;
- metadata leakage in logs, tests, documentation, or CI artefacts;
- failing `make security`;
- missing SBOM artefact for a release candidate.
