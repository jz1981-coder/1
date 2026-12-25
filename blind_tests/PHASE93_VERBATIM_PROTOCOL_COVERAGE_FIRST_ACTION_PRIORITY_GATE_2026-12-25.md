# Phase93 — Verbatim Protocol Coverage Evidence and First-Action Priority Gate

Date: 2026-12-25
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Head at test: 6ef98b1d0e958d0266e459dc345af0c2c4850f58
EC workflow: 51811282168
Package refresh workflow: 51811179517

## 1. Why this phase was required

Phase92 demonstrated that a model can list every host-required protocol check ID and cite an existing request ID while the request text does not actually perform that check. Examples included a mechanical pump-motor coupling check claimed against an actuator/valve request, and drive feedback checks claimed against a bus-status request.

A structural ID-completeness test alone therefore permits false coverage.

## 2. Implementation

### A. Host-owned required-check catalog

- Added `build_protocol_required_check_catalog()` to generate stable check IDs for all 48 reusable protocols.
- The catalog uses each protocol's explicit `required_checks`, or its functional chain/decision rule when the protocol uses that form.
- The actual prompt payload now includes the complete host-generated `protocol_required_checks` mapping.
- The runtime entry attaches the same host mapping to every method-v2 strategy packet; the model cannot choose its own check inventory.

### B. Verbatim evidence for every covered/deferred check

Each relevant/unknown protocol review must classify every host check exactly once:
- `covered_by_request`
- `deferred_to_later_round`
- `not_applicable`
- `unavailable`

For covered/deferred rows:
- `coverage_evidence` must exactly equal the host's required-check text;
- that exact text must appear in the cited request's question/action;
- cited request IDs must exist and belong to the protocol's candidate request list.

For not-applicable/unavailable rows:
- request IDs and coverage evidence must be empty;
- a case-grounded reason and Engine fact IDs are required.

This makes it impossible to pass merely by listing a check ID against an unrelated action description.

### C. Explicit first-action priority

The physical-backtrace scan now requires `first_action_priority`:
- selected request ID must match the selected action mapping;
- covered check IDs must exactly match the checks actually marked as covered by that first request;
- separated mechanism IDs must come from the Engine mechanism set;
- a case-grounded priority reason is required;
- when specialist protocols are relevant, the first action must directly cover at least one required check.

The general physical-reasoning fallback remains valid when no specialist protocol applies.

## 3. Regression tests

Added/updated tests for:
- all 48 host protocol IDs and their check catalog;
- complete check coverage for relevant/unknown protocols;
- missing/duplicate check rejection;
- not-indicated protocols cannot claim check coverage;
- not-applicable/unavailable rows require reason and basis facts;
- verbatim evidence must equal the host check text;
- required-check text must appear in the cited request;
- first-action priority must match the selected action mapping;
- first-action covered-check IDs must match the selected request.

## 4. Automated verification

<badge color="success">PASS</badge> GitHub Actions EC structural validator, run 51811282168.

| Test suite | Result |
|---|---:|
| Experience Compiler tests | 606 passed |
| Engine runtime inbox tests | 123 passed |
| Total | **729 passed** |

The upload-package refresh workflow 51811179517 also completed successfully. The minimal Knife runtime ZIP was refreshed on the `装载件` branch. No merge to `main` occurred.

The rendered Phase92 prompt was verified to contain:
- all 48 protocol definitions and 228 host required-check entries;
- verbatim coverage-evidence requirement;
- first-action priority requirement.

## 5. What this proves—and what it does not

Proved:
- The host, not the model, owns the required-check inventory.
- Relevant/unknown protocols cannot silently omit a required check.
- A coverage claim must be textually present in the cited request.
- The selected first action must explicitly identify which checks it performs and which Engine mechanisms it separates.
- Structural and runtime regression suites pass on the recorded commit.

Not proved:
- That the model's copied check text is physically realistic or semantically sufficient.
- That the model ranks the highest-information check first in unseen cases.
- That root-cause accuracy is stable across independent sessions.
- That the full runtime packet passes for a real target-model response.
- Yuanbao compatibility or technician field performance.

Phase92's frozen output predates this gate and is not retroactively treated as passing it.

## 6. Acceptance

**Phase93 structural gate: PASS.**

**Knife reasoning: NOT ACCEPTED.** Phase92 first-action quality remained 3/6; the new gate addresses false coverage claims but still requires fresh blind testing and full runtime packet validation.

## 7. Next phase

Phase94 must use a fresh answer-hidden set. The model must produce the complete runtime packet, including exact required-check evidence and first-action priority. Freeze the output before reveal, run it through the actual runtime validator, then score first-action quality and root-cause compatibility separately. Do not reuse the revealed Phase91/92 cases as blind evidence and do not test Yuanbao yet.

## 8. Repository safety state

- `main` remains at `e72a903e8d5ddf4d4991938558b95ef297fc6ae2`; no merge or auto-merge was performed.
- The Knife redesign pull request remains open and draft.
- The latest runtime upload-package refresh was pushed to `装载件` at commit `6b68f292`.
