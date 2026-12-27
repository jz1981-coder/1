# Knife holdout predictions — C773/C774/C775
Status: FROZEN BEFORE ANSWER LOOKUP
Source: case-library symptom table, Files result turn59file0/turn59file3.
C773 symptom already contains a specific test action and its observed effect; treat it as a low-blindness causal-reconstruction case, not an independent blind symptom-only case.
Single-context ChatGPT simulation; not target runtime execution.

## C773 — DEH intermediate variable force during #1 intermediate-pressure valve test closes valves #1–#4 and load falls sharply
### Engine candidate mechanisms
M1 — shared/interconnected variable assignment or copy logic causes one forced intermediate variable to feed multiple valve commands.
- Support: forcing one named intermediate variable is followed by multiple valve closures.
- Prediction: offline logic/assignment trace shows the four valve flow variables are chained or share an upstream intermediate.
M2 — force/unforce or test-permissive logic incorrectly affects multiple channels.
- Support: event occurs during a test with a forced variable.
- Prediction: force table, cross-reference and sequence logic show a common test-state path.
M3 — common hydraulic/control supply or actuator trip causes multiple valves to close.
- Against/unknown: timing is directly tied to forcing a specific software variable, but physical common cause remains possible.
- Prediction: actuator/control supply state changes before or independently of the variable assignment.
### Selected first action
A — preserve the force table, SOE and exact DEH logic version; perform a read-only cross-reference of the forced intermediate variable to all four valve command calculations, without repeating the force test.
Boundary: forced intermediate variable → four individual valve flow/command variables.
Window: exact test event and the logic version active at that time.
Core observation: whether the four valve commands are independently assigned or are chained/shared through the same intermediate variable.
Branches:
- A1: common/chained assignment found → Engine raises M1; verify offline logic correction and independent channel mapping under approved change control.
- A2: assignments are independent → Engine retains M2/M3; inspect force handling/test sequence and actuator/control supply chronology.
Safety: do not repeat a live force test on an operating turbine. Any validation requires approved outage/test procedure and authorized control/protection personnel.

## C774 — repeated Siemens CPU failures and intermittent communications in chemical dosing/control system
Symptom: four CPUs have failed since commissioning; communications frequently interrupt; automatic chemical dosing and remote DCS monitoring unreliable.
### Engine candidate mechanisms
M1 — common power quality/voltage or supply design defect damages CPU hardware and interrupts communications.
- Prediction: abnormal supply/return voltage, transient or grounding reference at CPU inputs coincides with failure.
M2 — inadequate electrical isolation between power, analog/digital signals and communication interfaces creates conducted interference/common-mode stress.
- Prediction: isolation boundary or shared reference path allows disturbance propagation.
M3 — grounding/shielding/EMC installation design defect causes common-mode currents or transient coupling.
- Prediction: grounding topology, shield termination or cable routing shows a shared defect correlated with events.
M4 — CPU model/firmware/configuration or environmental defect.
- Prediction: failures follow a particular hardware/software batch or thermal/environmental condition rather than common electrical installation.
M5 — independent CPU failures plus separate communication fault.
- Against: repeated failures and recurring communication symptoms in one system suggest common cause, but do not prove one.
### Selected first action
A — before replacing/restarting another CPU, capture and compare the actual power-supply input, 0V/reference and protective-earth/shield arrangement at one failed/affected CPU rack and one healthy peer rack, using approved isolated test methods and existing records.
Boundary: plant electrical supply/ground reference → CPU rack and communication/signal interfaces.
Window: current intermittent communication fault and retained history from previous CPU failures; do not wait for another CPU to burn.
Core observation: whether affected and healthy racks share abnormal supply/reference potential or an improper common grounding/isolation path.
Branches:
- A1: abnormal supply/reference or shared grounding/isolation defect found → Engine raises M1/M2/M3; next localize the common path and correct under electrical/functional safety review.
- A2: supply/reference and isolation appear normal → Engine retains M4/M5; compare failure history by CPU batch, temperature, firmware and communication interface.
Safety: this is a hazardous process-control system. Measurements and isolation checks are for qualified personnel; do not disconnect protective earth or shields on a live system as an experiment.

## C775 — bearing temperature exceeds trip threshold; HMI shows alarm but PLC does not trip
### Engine candidate mechanisms
M1 — PLC and HMI use different engineering ranges/scaling, so the PLC's internal value is lower than the displayed/actual temperature.
- Support: alarm display and trip behavior disagree at a stated threshold.
- Prediction: raw analog input/register and scaled engineering value differ between PLC and HMI configuration.
M2 — PLC trip comparison logic or threshold constant is wrong/disabled.
- Prediction: PLC internal engineering value is correct but comparison threshold, enable or trip path is wrong.
M3 — sensor/transmitter calibration or wiring makes actual temperature and PLC input disagree.
- Prediction: independent reference measurement disagrees with transmitter/PLC raw input.
M4 — HMI alarm is generated from a different tag/path than PLC trip logic.
- Prediction: alarm tag and trip comparison use different addresses/scales.
### Selected first action
A — at the same timestamp, compare the actual temperature reference, raw PLC analog input, PLC engineering-unit value and HMI displayed value using the existing tag/configuration records; do not change the trip threshold first.
Boundary: sensor/transmitter → PLC raw input → PLC scaled value → HMI displayed value.
Window: current over-temperature alarm, before configuration edits.
Core observation: whether PLC and HMI represent the same raw input using the same engineering range and units.
Branches:
- A1: raw input is consistent but PLC/HMI scaling differs → Engine raises M1/M4; correct the mapping under change control and independently verify trip logic.
- A2: scaling is consistent → Engine retains M2/M3; check sensor calibration and the actual PLC comparison/enable path.
Safety: do not lower, raise or bypass a protective trip setpoint as a diagnostic experiment. Keep independent protection in service.

## Method-use audit
Reasoning proxies: preserve event and logic version; inspect shared-variable fan-out rather than repeat a dangerous force; treat repeated component failures as common-cause evidence; compare actual power/ground/isolation boundaries; compare raw values and scaled values across controller/HMI. No production Engine snapshot or actual K/D/B/Q retrieval trace supplied.
