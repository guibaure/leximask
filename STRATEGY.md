# LexiMask Strategy Memo

## 1. Purpose of this memo

This memo records LexiMask's product strategy, architectural direction, hardening
status, and operational risks. It is a living governance document, not a copy of
`docs/quality-strategy.md`.

The quality strategy defines how confidence is tested. This memo defines where
the project has come from, where it currently stands, and which risks and
workstreams should shape future development.

## 2. Original project intent

Fact: LexiMask is a deterministic, reversible lexical repository masking CLI. It
rewrites mapped terms across file contents, file names, and directory names.

Fact: LexiMask is intentionally lexical, not semantic. It does not attempt AST
rewriting, language-aware refactoring, binary document rewriting, or behavioural
equivalence proofs.

Fact: the main safety boundary is destructive filesystem rewriting. `apply` and
`reverse` operate on repository trees and therefore must fail before unsafe
writes, preserve enough metadata for exact restoration, and avoid partial writes
as an accepted final state.

The highest-value guarantees are:

- determinism for identical inputs;
- fail-fast validation before mutation;
- exact reversibility;
- sidecar metadata for lossless reconstruction;
- digest checks for source, transformed, and metadata drift;
- no partial repository writes as an accepted outcome.

## 3. Development trajectory

Fact: the repository now implements a working `plan -> apply -> reverse` CLI with
mapping validation, path rewriting, sidecars, state manifests, digest checks,
collision detection, passthrough handling, package smoke tests, Docker smoke
tests, CI, and a dedicated quality strategy.

Inference: the project began, or was quickly framed, as a safety-critical
repository transformation tool rather than a simple replacement script. The
architecture, tests, and documentation all centre on deterministic reversible
rewriting.

Inference: the current direction is operational hardening: static gates, security
scans, recovery documentation, metadata-sensitivity policy, performance
baselines, and repeatable runtime validation.

## 4. Current state

Current maturity:

- functional Python CLI;
- layered source architecture;
- mapping, matcher, casing, path, filesystem, metadata, and workflow tests;
- 100% branch coverage gate;
- package smoke validation;
- Docker smoke validation;
- Linux and Windows CI;
- repository-specific quality strategy.

Current constraints:

- no HTTP or RPC API;
- no database schema;
- no authentication or authorisation layer;
- no background job scheduler;
- local filesystem state is the main operational boundary.

## 5. Completed work

Completed core work:

- mapping CSV validation;
- deterministic longest-match rewriting;
- case-preserving replacement metadata;
- path rewriting for files and directories;
- persisted plan, state, and sidecar metadata;
- source and transformed digest validation;
- preserved and ignored passthrough handling;
- atomic staging and directory replacement;
- installed-package smoke validation;
- Docker bind-mounted smoke validation;
- quality strategy documentation;
- project strategy memo;
- recovery runbook;
- metadata-sensitivity guide;
- Ruff lint and format checks;
- mypy static typing gate;
- Bandit Python SAST;
- pip-audit dependency audit;
- Gitleaks secret scanning;
- CodeQL Python analysis;
- Trivy container scanning;
- CI SBOM generation;
- benchmark harness and CI smoke profile;
- performance baseline documentation.

## 6. Active workstreams

Active hardening workstreams:

- none. Remaining work is follow-on governance and larger-scale validation.

Each workstream should remain on a dedicated branch and should update this memo
when its work lands.

## 7. Remaining work

Remaining maturity gaps:

- larger-scale performance baselines;
- signed release artefacts;
- periodic base-image refresh evidence.

## 8. Strategic risks

Lexical replacement can preserve exact reversibility while still breaking
project semantics after `apply`. This is a product-scope risk, not a bug in the
lexical model.

Mitigation:

- keep the tool explicitly lexical;
- require project-specific validation for transformed repositories;
- avoid claiming semantic safety.

Scope expansion could weaken the safety contract if LexiMask tries to support
binary artefacts, semantic refactoring, distributed execution, or hosted
operation without dedicated design.

Mitigation:

- broaden supported formats only through explicit versioned review;
- keep business rules in the domain/application layers;
- preserve fail-fast behaviour as a release blocker.

## 9. Operational risks

The most severe operational risk is repository damage during `apply` or
`reverse`.

Mitigation:

- keep staging and atomic replacement;
- keep drift validation before mutation;
- document recovery paths for interrupted operations;
- prefer restoration from known-good backups over sidecar editing.

Cross-platform path behaviour remains a material risk because metadata is
persisted and later reused.

Mitigation:

- keep Windows CI;
- serialise repository-relative metadata paths with POSIX separators;
- do not merge path changes without platform-specific tests.

## 10. Security and metadata-sensitivity risks

LexiMask metadata may contain sensitive repository-derived information and must
be treated as sensitive local operational state.

Sensitive metadata may include:

- original or transformed path names;
- mapping-derived terms;
- original text fragments;
- transformed offsets;
- file digests;
- repository structure;
- workflow state.

Files requiring explicit protection include:

- `.leximask/plan.json`;
- `.leximask/plan.txt`;
- `.leximask/state.json`;
- `.leximask/sidecars/**/*.leximask.json`.

Metadata must not be committed, published, logged, or shared unless the operator
intentionally shares reversible transformation state.

## 11. Quality and release posture

Current quality posture:

- compile checks exist;
- behavioural tests exist;
- branch coverage is enforced;
- package smoke tests exist;
- Docker smoke tests exist;
- static gates exist;
- local Python security checks exist;
- benchmark smoke exists;
- CI validates Linux and Windows paths;
- CI runs dependency, secret, SAST, container, and SBOM security workflows.

Missing quality posture:

- large-scale performance baseline evidence;
- signed release evidence;
- base-image refresh evidence.

New gates must complement existing behavioural tests rather than replace them.

## 12. Open questions

- Should LexiMask document a restricted Unicode matching contract, or support
  full Unicode casefolding edge cases explicitly?
- Which project types should be used for long-term real-world runtime
  validation?
- What is the release policy for sidecar/state format changes?
- Should large-scale benchmark results be required for every release or only for
  release candidates?
- Should high-severity findings always block release, or should some classes use
  a documented time-bound exception process?

## 13. Recommended next steps

1. Add and maintain this strategy memo.
2. Add Ruff and mypy gates locally and in CI.
3. Extend performance baselines beyond the tiny smoke profile.
4. Align README, PR template, quality strategy, Makefile, and CI entrypoints.
5. Define signed release and base-image refresh processes.

## 14. Change log

| Date | Branch | Change |
| --- | --- | --- |
| 2026-06-03 | `chore/strategy/project/governance-memo` | Added the root strategy memo with project intent, trajectory, current state, risks, hardening gaps, and next workstreams. |
| 2026-06-03 | `docs/operations/recovery/metadata-sensitivity` | Added operator recovery and metadata-sensitivity guidance, README links, PR review checks, and quality-strategy references. |
| 2026-06-03 | `chore/quality/static-gates/ruff-mypy` | Added Ruff and mypy as local and CI static quality gates. |
| 2026-06-03 | `chore/security/scans/supply-chain-ci` | Added local and CI security scans for Python SAST, dependency audit, secrets, CodeQL, container vulnerabilities, and SBOM generation. |
| 2026-06-03 | `chore/performance/baselines/benchmark-harness` | Added a repeatable benchmark harness, CI smoke profile, local baseline documentation, and benchmark validation targets. |
| 2026-06-03 | `chore/ci/hardening/quality-entrypoints` | Aligned CI branch triggers, compile entrypoints, and PR validation evidence with the implemented hardening gates. |
