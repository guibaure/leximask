# LexiMask Project Strategy

Last updated: 2026-06-03

## 1. Purpose

LexiMask is a deterministic, reversible lexical masking tool for repositories. Its
job is to transform sensitive terms across file contents, file names, and
directory names, then restore the original repository exactly by using recorded
metadata rather than reverse-replacement heuristics.

The project is intentionally scoped as a filesystem-mutating CLI. It is not a
semantic refactoring engine, an AST-aware code transformer, a hosted service, or
a general binary document processor.

## 2. Strategic Contract

The non-negotiable product contract is:

- deterministic output for identical inputs;
- fail-fast validation before any mutating write;
- exact reversibility, including case and path reconstruction;
- sidecar and state metadata as part of the correctness model;
- no partial repository rewrite as an accepted end state;
- explicit operator evidence through plans, reports, digests, and tests.

Every feature should be judged against this contract before implementation.

## 3. Current Architecture

LexiMask has a small layered architecture:

- interface layer: CLI parsing and operator-facing commands in `src/leximask/cli.py`;
- application layer: planning, reporting, applying, reversing, and workflow validation;
- domain layer: mapping validation, deterministic matching, casing, and path rewriting;
- infrastructure layer: filesystem traversal, ignore rules, digests, metadata paths, plan
  serialisation, sidecars, and atomic directory replacement;
- devtools layer: optional validation helpers for development-time runtime tests.

This structure is appropriate for the current scope. Future additions should
preserve these boundaries rather than introducing broad service or framework
abstractions.

## 4. Evolution

The project appears to have evolved through four stages:

1. Contract definition: deterministic, bidirectional lexical transformation with
   strict reversibility and fail-fast collision handling.
2. Core implementation: `plan -> apply -> reverse`, mapping validation, sidecar
   metadata, digest checks, passthrough handling, and atomic replacement.
3. Quality hardening: 100% branch coverage, Windows path tests, package smoke
   tests, Docker smoke tests, PR evidence, and a quality strategy.
4. Runtime validation: real-project validation against the Pallets Click codebase
   is being developed as an opt-in runtime exercise.

At the time of this document, the runtime-validation work is branch-local work
on top of the current development branch. It should be merged only when its CI,
documentation, ignore handling, and operator workflow are aligned.

## 5. Present State

The stable product surface is:

- `leximask plan --input <repo> --mapping <mapping.csv>`;
- `leximask apply --input <repo>`;
- `leximask reverse --input <repo>`;
- `.leximaskignore` passthrough controls;
- `.leximask/plan.json`, `.leximask/plan.txt`, `.leximask/state.json`, and
  per-file sidecars;
- source-tree, installed-package, and Docker validation paths;
- Linux and Windows CI coverage for the core workflow.

The current implementation is strongest around filesystem safety, plan/apply
separation, drift detection, path collision handling, metadata path portability,
and workflow-level regression tests.

## 6. Active Direction

The project should continue towards operational assurance rather than feature
sprawl. The next workstreams should be:

- project strategy and governance documentation;
- lint and type-check gates;
- dependency audit and secret scanning;
- container scanning and SBOM generation;
- recovery runbook and failure-drill validation;
- repeatable performance benchmarks at the stated repository scale;
- Unicode matching semantics audit;
- metadata sensitivity guidance.

These workstreams should remain in dedicated branches. Each branch should have a
single purpose, explicit validation evidence, and a commit message explaining
what changed, why, and the main constraints.

## 7. Key Risks

### 7.1 Destructive Filesystem Operations

The most severe risk is corrupting or partially replacing a repository. The
staging and atomic replacement model reduces that risk, but recovery behaviour
must remain heavily tested and documented.

Mitigation:

- keep apply and reverse rollback tests;
- add an operator recovery runbook;
- document expected handling for leftover staging or backup directories.

### 7.2 Metadata Sensitivity

Plan, state, and sidecar files can contain transformed text, path names, offsets,
digests, and original text fragments. They should be treated as sensitive local
state.

Mitigation:

- document `.leximask/` sensitivity clearly;
- keep `.leximask/` ignored in target repositories;
- avoid uploading sidecars to public issue reports or logs.

### 7.3 Lexical Replacement Semantics

LexiMask rewrites lexically. It can preserve bytes and reversibility while still
changing project semantics after apply.

Mitigation:

- keep runtime validation against real projects;
- make semantic safety a caller responsibility;
- require project-specific post-apply tests where the transformed repository must
  remain executable.

### 7.4 Unicode Case Folding

The matching model uses case-insensitive matching. Full Unicode case folding can
expand or alter length in some cases, which may affect offset reasoning if broad
Unicode support is expected.

Mitigation:

- add Unicode casefold regression tests;
- decide whether LexiMask supports unrestricted Unicode terms or documents a
  simpler, code-point-stable matching contract.

### 7.5 Supply Chain and Security Controls

Current quality gates focus on correctness, packaging, Docker smoke, and coverage.
They do not yet provide dependency vulnerability scanning, secret detection,
SAST, container vulnerability scanning, or SBOM evidence.

Mitigation:

- add scanning gates in dedicated branches;
- keep dependency additions minimal;
- block release on high-confidence critical vulnerabilities or committed secrets.

## 8. Roadmap

### Immediate

- keep this `STRATEGY.md` updated after material changes;
- reconcile the runtime-validation branch with `main`;
- ensure runtime artefacts remain untracked and disposable;
- keep Windows CI passing for all path-related tests.

### Near Term

- add Ruff with a narrow, maintainable ruleset;
- add mypy or Pyright after reviewing current typing friction;
- add dependency audit and secret scanning;
- document `.leximask/` metadata sensitivity in README;
- add recovery runbook coverage for interrupted apply and reverse.

### Medium Term

- add benchmark harnesses for large text, many rules, deep trees, and many files;
- add container scanning and SBOM generation;
- formalise release criteria and release-candidate checks;
- evaluate signed release artefacts.

## 9. Governance Rules

- Do not broaden supported file types silently.
- Do not change mapping, sidecar, state, or plan formats without explicit format
  version review.
- Do not weaken fail-fast behaviour for convenience.
- Do not introduce dependencies unless they reduce real risk or complexity.
- Do not merge path-handling changes without Windows-focused regression tests.
- Do not treat 100% branch coverage as sufficient operational assurance.

## 10. Update Protocol

Update this document when:

- the product scope changes;
- plan, state, sidecar, mapping, or ignore formats change;
- a new quality gate is added;
- a new runtime validation project is introduced;
- a material risk is discovered or retired;
- release or recovery expectations change.

Each update should state the new fact, the reason it matters, and any remaining
risk or follow-up work.
