# Phase 11 Knife blind predictions — C632, C633, C639
Date: 2026-12-19
Branch: redesign/knife-diagnostic-strategy-v2
Baseline head before prediction: 5169855a76ec406fe219f78d53b911c1022b748b
Status: predictions frozen before reading answer-table rows for these case IDs.
Selection rationale: test localized false measurement, intermittent field-signal continuity, and load/time-dependent control-power collapse. These cases are not assumed to share one cause.

## Scoring contract
- Strict exact-root hit requires naming the specific initiating component/condition disclosed by the answer.
- Causal-family coverage is scored separately and cannot substitute for exact-root hit.
- First action must distinguish competing physical mechanisms using a feasible safe observation/test.
- No assumptions about special loggers, drawings, spare parts, or access to unsafe live circuits.
- Source-linked or generic cases are not counted as independent confirmed incidents.

## C632 — Temperature巡检仪 intermittently reports one fixed point as too hot
### Frozen facts
- A temperature巡检仪 cyclically checks key production-line points.
- Over the last two days, it intermittently reports one fixed point as excessively hot.
- The report concerns one fixed measurement point, not an established real process overtemperature.
- Sensor type, channel topology, actual temperature and alarm timing are unknown.

### Prediction
- Root-cause stance: do not treat the reported high temperature as a proven process overheat. First establish whether the physical point is hot or the measurement chain is generating a false high value.
- Leading mechanisms:
  1. Intermittent sensor/thermocouple/RTD connection or connector contact causing an unstable input.
  2. Channel-specific measurement module, compensation/reference, or wiring fault.
  3. A real local temperature excursion remains possible but is not yet proven.
- Best first action: at the next naturally occurring alarm, compare the suspect point's independent local temperature (using an approved suitable instrument) with the巡检仪 reading at the same time; also compare an adjacent/known-stable channel only if the equipment's existing setup makes that comparison valid. Record whether the displayed value is stable, jumps, or drifts.
- Branches:
  - Independent temperature is also high → investigate actual process heating, cooling/flow/load conditions at that point.
  - Independent temperature normal while巡检仪 is high/jumping → measurement chain is leading.
  - Fault follows the sensor/connector when swapped only under an approved de-energized procedure → sensor/connector path.
  - Fault remains on the same channel after an approved sensor-side substitution → channel/input module, compensation or wiring path.
  - Fault appears with cable movement/temperature/vibration → intermittent connector/termination/cable path; do not flex live hazardous wiring to provoke it.
- Exact component prediction: withheld.

## C633 — Underground mine safety-monitoring sensors frequently show disconnection/data interruption
### Frozen facts
- Sensors in a mine safety-monitoring system frequently report disconnection and data transmission interruption.
- This affects normal monitoring of hazardous gases.
- Source concerns aviation-style plug connectors and reliability in underground conditions.
- The symptom does not identify whether the break occurs at sensor power, signal wiring, connector contact, fieldbus/network, or central acquisition.

### Prediction
- Root-cause stance: the common symptom is loss of end-to-end availability, not proof that the sensor itself is defective. Because connectors are explicitly part of the source context, connector/termination integrity is a leading but not yet confirmed interface.
- Leading mechanisms:
  1. Connector contact resistance/intermittent continuity under vibration, moisture, corrosion, dust or repeated mating.
  2. Cable/strain-relief damage near the connector or junction.
  3. Power or communication interruption upstream/downstream of the sensor.
- Best first action: use the system's existing alarm/status indication to identify whether the same sensor repeatedly drops, whether multiple sensors on the same branch drop together, and whether power-loss vs communication-loss status is distinguished. Inspect accessible de-energized connector/cable interfaces under site safety procedures; do not disturb underground hazardous-area circuits while energized.
- Branches:
  - One sensor only, same local connector/cable region → local interface/strain relief becomes leading.
  - Several sensors on one branch drop together → shared branch supply/communication trunk or junction.
  - Sensor remains powered but communication status disappears → signal pair, connector pin mapping, bus termination or network path.
  - Power status disappears first → supply/return path, connector power pins or branch protection.
  - Drops correlate with vibration/water/dust exposure → environmental sealing, retention and mechanical strain become leading.
- Exact component prediction: withheld.

## C639 — PLC and remote I/O restart after prolonged continuous production
### Frozen facts
- A production line runs normally when unloaded.
- After continuous production for some time, PLC and remote I/O begin losing power/restarting.
- Both controller and remote I/O are affected, suggesting a possible shared dependency, but the actual power topology is not supplied.
- The trigger is time/load dependent rather than an immediate start-up fault.

### Prediction
- Root-cause stance: prioritize a common upstream dependency or heat/load-dependent supply failure over simultaneous independent PLC and remote-I/O failures. Do not assume the common dependency is 24 V until topology and measurements confirm it.
- Leading mechanisms:
  1. Control-power supply or upstream feed loses regulation/thermal capacity after sustained load.
  2. Shared 24 V branch/return or common terminal develops load-dependent voltage drop/intermittency.
  3. Cabinet thermal rise causes supply, terminal or protection device to become unstable.
  4. If power remains stable, a common reset/communication/control event may imitate simultaneous power loss.
- Best first action: during a naturally occurring production run, capture the actual voltage at the controller and remote-I/O supply terminals immediately before/during the restart, while noting whether both devices reset together and whether the supply source output also changes. Use existing safe monitoring points or qualified personnel; do not open live hazardous panels.
- Branches:
  - Source output and both device terminals fall together → source capacity, upstream feed or shared supply.
  - Source output stable but both device terminals fall → shared distribution/return/terminal path.
  - Only one device terminal falls → local branch/connector/protection.
  - Supply voltages remain in specification through the reset → investigate reset input, watchdog, network/common control event, grounding/EMC and thermal faults.
  - Fault onset tracks cabinet temperature or sustained current → thermal derating/overheating or temperature-sensitive connection becomes leading.
- Exact component prediction: withheld.

## Cross-case discipline
- C632 tests whether a false process indication can be separated from a real physical process change before replacing a sensor.
- C633 tests connector-level localization versus branch/common communication loss.
- C639 tests whether a time/load-correlated multi-device reset is traced to the shared physical supply boundary rather than guessed as a PLC defect.
- No single component or case-specific rule is proposed. Any contract change requires a repeated invariant across independent cases and a new holdout test.
