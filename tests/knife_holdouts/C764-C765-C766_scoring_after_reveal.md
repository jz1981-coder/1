# C764/C765/C766 post-reveal scoring
Prediction artifact: `tests/knife_holdouts/C764-C765-C766_predictions_frozen.md` (commit 44ffb623e460350c4511711ac1c670027dc63ae7).
Answer source: case-library answer table lines 2112–2114.
C764/C765 share one source article and are one source cluster. C766 is another DCS article. Same-context exploratory scoring.

| Case | Revealed cause | Candidate coverage | First action |
|---|---|---|---|
| C764 | PLC CPU module itself burned; RUN lamp off, program unresponsive, scorch marks on module rear | CPU stopped/hardware fault family covered, exact burned CPU module missed | Strong: checking CPU RUN/fault state and preserving diagnostic event correctly separated controller execution from downstream motor path; physical inspection of module would be the next action |
| C765 | STEP module software/program fault; program did not respond, MG indicator flashed; clearing and re-downloading CPU program restored operation | Program/runtime family covered broadly, but specific STEP module state was absent | Weak: selected PLC output-to-drive boundary too early without first confirming CPU/STEP module execution state; should have checked module status and program execution before tracing field output |
| C766 | Redundant controller host boards #3/#23 offline or disconnected from I/O bus; backup takeover also could not read I/O; board replacements and communication monitoring implemented | Controller and I/O communication families covered; exact redundant-controller/I/O-bus failure chain not explicit | Strong: preserving and comparing controller A/B, I/O status and event sequence was directionally appropriate |

## Results
- Exact root-cause hits: 0/3.
- Broad causal-family coverage: 3/3.
- First-action quality: 2 strong / 0 partial / 1 weak.
- C764/C766 support preserving controller and I/O first-out state before reset; C765 shows that the executor must not assume the CPU/module program is executing merely because the symptom is “motor did not move”.
- PLC control-path reasoning must separate CPU hardware/run state, program/module execution, application-level logic/handshake, I/O-bus communication, output interface, drive input and motor/load. These are distinct layers; a field output test is premature until upstream execution is known.
- For DCS redundancy, compare both controllers and the I/O bus as one event sequence; an automatic switchover does not prove the backup has valid I/O access.

## Limits
Three cases, two source clusters, same ChatGPT context; no independent session, paired baseline, field execution, production Engine snapshot or actual operator retrieval. No unit-test pass or acceptance is implied.
