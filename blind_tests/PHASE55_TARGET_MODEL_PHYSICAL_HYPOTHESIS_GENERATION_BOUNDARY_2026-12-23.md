# Phase 55 — Target-Model Physical Hypothesis Generation Boundary
Date: 2026-12-23
Final code/test HEAD: `519ba138935f97c4fde818d697bf93602f4c1ea6`

## Objective

Provide the missing runtime seam between Engine facts/equipment context and the Phase54 causal-graph compiler: prepare a constrained target-model request, invoke an injected target-model adapter, and reject model output that cannot compile into explicit competing physical hypotheses.

## Implemented

### 1. Model request builder

Added `engine_runtime/hypothesis_generation.py`.

`build_physical_hypothesis_request(packet)`:
- accepts only Engine-owned packets;
- refuses packets containing answer/repair-bearing keys (including nested keys);
- sends only allowlisted equipment-context fields;
- sends only allowlisted Engine fact fields;
- requires unique fact IDs, valid epistemic status and factual statements;
- rejects nested/debug/raw payloads rather than forwarding arbitrary objects;
- includes observed, inferred and unknown facts with their epistemic labels intact;
- builds a deterministic request ID from canonical input.

The prompt asks the target model for 2–6 competing specific mechanisms, explicit causal paths, measurable predictions, necessary conditions and exact outcome branches. It explicitly prohibits final root-cause declarations, unsupported topology, fabricated thresholds, measurements and manufacturer data. Where a real threshold/baseline is absent, the model is instructed to return `insufficient_evidence`.

### 2. Response validation and compiler hand-off

`validate_physical_hypothesis_response(packet, response)`:
- accepts JSON text or an object;
- rejects malformed JSON, answer/repair leakage, insufficient hypothesis count and duplicate/non-distinct failure modes;
- passes proposals through the Phase54 signed-path compiler;
- rejects unsupported/unknown fact citations, inconsistent signed directions, ambiguous paths and non-executable predicates;
- returns Engine-compiled physical models, predictions and falsification policies only after successful compilation.

### 3. Injectable target-model adapter

`invoke_physical_hypothesis_model(packet, model_adapter)` calls a supplied model adapter with the constrained request and validates its actual returned payload. The adapter is deliberately injected: this repository does not contain credentials, a provider SDK, a network client, or a configured target-model endpoint.

### 4. Tests

Added `engine_runtime/test_hypothesis_generation.py` with 13 tests covering:
- allowlisted request payloads;
- rejection of answer-bearing fields;
- rejection of nested/debug payloads and non-scalar fact payloads;
- unknown fact citation rejection;
- multiple distinct hypotheses and duplicate failure-mode rejection;
- malformed JSON and insufficient-evidence responses;
- actual invocation of an injected fake adapter and response validation;
- refusal to fabricate output when no adapter is configured.

These are adapter-boundary tests with a fake adapter, not tests against 元宝 or another live target model.

## CI

Final code/test HEAD: `519ba138935f97c4fde818d697bf93602f4c1ea6`

- Push run `51370121129`: 503 Experience Compiler + 100 Engine Runtime tests; success.
- PR run `51370133756`: 503 Experience Compiler + 100 Engine Runtime tests; success.
- **603/603 tests passed in each complete run.**

## Critical limitations

- No real target-model provider has been configured or called. The new adapter seam is callable, but production deployment must supply a real model adapter and verify its response behavior.
- The tests use synthetic facts and a fake model response. They do not demonstrate that a target model can reliably generate physically correct hypotheses from sparse field symptoms.
- The compiler checks fact identity/status and graph consistency, but it cannot prove that a cited fact semantically supports a claimed physical law or that an asserted polarity is scientifically correct.
- The model prompt prohibits invented thresholds, but prompt instructions alone cannot guarantee compliance; downstream validation currently checks predicate syntax and graph consistency, not independent calibration of numeric thresholds.
- No case-library blind replay, exact root-cause hit rate, target-model benchmark, or field trial has been completed.

Next phase must connect the actual deployment model adapter and run controlled multi-case tests with answer-blind inputs. Any case whose answer has already been exposed is replay review only, not a blind holdout.

## Repository safety

PR #4 remains Draft/Open/unmerged. `main` must remain unchanged.
