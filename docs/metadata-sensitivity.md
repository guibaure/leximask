# LexiMask Metadata Sensitivity Guide

## 1. Scope

This guide explains why LexiMask metadata is sensitive and how operators should
handle `.leximask/` artefacts. It applies to local repositories, CI logs, support
requests, incident reports, and any shared archive of transformed workspaces.

## 2. Sensitive metadata inventory

Protect these files:

- `.leximask/plan.json`;
- `.leximask/plan.txt`;
- `.leximask/state.json`;
- `.leximask/sidecars/**/*.leximask.json`.

## 3. Why metadata can be sensitive

LexiMask metadata can reveal repository-derived information even when source
files have been transformed. Metadata may expose:

- original or transformed path names;
- mapping-derived terms;
- original text fragments;
- transformed offsets;
- file digests;
- repository structure;
- operational timing or workflow state.

Sidecars are necessary for exact reversal, but that also means they may contain
fragments of the original repository state.

## 4. Files requiring protection

`.leximask/plan.json` stores the machine-readable plan used by `apply`.

`.leximask/plan.txt` stores the human-readable plan report and may expose path
names and planned transformations.

`.leximask/state.json` stores applied workflow state required by `reverse`.

`.leximask/sidecars/**/*.leximask.json` stores per-file reversal metadata,
including original text fragments and transformed offsets.

## 5. Safe handling rules

- Do not commit `.leximask/` artefacts.
- Do not publish `.leximask/` artefacts in public issue reports.
- Do not paste sidecar contents into chat, tickets, or logs unless the channel is
  approved for the underlying repository data.
- Store metadata with the same access controls as the repository being masked.
- Delete metadata only after reversal is complete or after a deliberate decision
  that exact reversal is no longer required.

## 6. Git and publication guidance

Target repositories should ignore `.leximask/`. If metadata is accidentally
committed:

- treat the event as potential repository data exposure;
- remove the artefacts from the branch;
- rotate or invalidate any exposed secrets if content suggests leakage;
- avoid assuming path obfuscation alone protected the original data.

## 7. CI and log guidance

CI jobs should avoid printing full plan, state, or sidecar JSON. Logs may include
high-level operation status, counts, and failure messages, but should not include
metadata payloads or original text fragments.

If CI archives transformed repositories for debugging, archive retention and
access controls must match the sensitivity of the source repository.

## 8. Incident response guidance

If `.leximask/` artefacts are exposed:

- identify which repository and mapping were involved;
- determine whether original path names or text fragments were present;
- preserve evidence without expanding distribution;
- remove the exposed artefacts from public locations;
- decide whether credential rotation or disclosure is required.

## 9. Operator checklist

- `.leximask/` is not committed.
- `.leximask/` is not included in public archives.
- Sidecars are not edited by hand.
- Metadata is retained until reversal is complete.
- Metadata access matches source repository access.
- Support requests redact plan, state, and sidecar payloads unless explicitly
  approved.
