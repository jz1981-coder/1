# Phase117 CI recheck trigger

This file is a deliberate source-controlled CI trigger after the Phase117 physical-connection adapter's initial test run exposed casing-only assertion mismatches. The adapter now preserves original equipment/terminal label casing in returned gap reports while comparing normalized keys internally. It also handles a missing source-artifact list without raising an iteration exception.

The CI run on this commit is the acceptance check for the corrected Phase117 code and tests. See `PHASE117_STRUCTURED_PHYSICAL_CONNECTION_EVIDENCE_2026-12-27.md`.
