# C804–C806 Knife predictions frozen before answer lookup

Freeze commit records the hypotheses and first actions before reading the corresponding diagnosis table. The case inputs are taken from the case-library symptom index only.

## C804 — F6 rolling-mill AGC cannot complete zeroing after work-roll replacement
**Known facts:** During normal work-roll replacement, zeroing begins; as the roll gap approaches, it cannot reach zero and the zeroing sequence cannot complete. No mechanical or electrical fault alarm is reported.

**Engine candidate set (not root-cause conclusions)**
1. Mechanical assembly/reference geometry changed during roll replacement: roll seating, chock/liner/positioning or residual gap.
2. Hydraulic positioning chain cannot complete the final approach: cylinder, servo valve, pressure/flow or leakage.
3. Position measurement/reference chain is offset or inconsistent with actual gap.
4. Zeroing sequence conditions/parameters are inconsistent with the current roll set or operating mode.

**Knife first action — one boundary**
At the OEM-approved safe zeroing inspection point, compare the *actual physical roll gap/approach state* with the AGC-reported position at the same near-zero command. Do not put hands or loose gauges into a nip; use the site's approved gap-measurement procedure and lockout requirements.

- Physical gap remains open and reported position tracks it: retain mechanical/hydraulic approach candidates; next distinguish mechanical obstruction from hydraulic inability.
- Physical gap reaches its reference but AGC reports residual offset: prioritize position transducer/reference/zeroing calibration path.
- No safe approved way to obtain the physical comparison: stop and mark blocked; do not infer from “no alarm”.

## C805 — continuous-caster straightener motor current fluctuates above the upper limit
**Known facts:** Operator reports large current fluctuation exceeding the upper limit; no further timing, load, phase or drive data is given.

**Engine candidate set**
1. Process-load variation at the straightener nip (billet condition, bite/load changes).
2. Mechanical transmission resistance varying with rotation (bearing, coupling, gear or roller alignment).
3. Drive/motor electrical fault or unstable supply/output.
4. Current measurement/feedback channel or threshold configuration error.

**Knife first action — one boundary**
Retrieve the drive's existing current trend for the same event window and align it with the available speed/rotation or billet-engagement timeline. Core observable: whether current peaks repeat at a fixed rotational phase/period or instead coincide with changing process engagement.

- Repeatable periodic peaks tied to rotation: prioritize rotating mechanical transmission/roller condition.
- Peaks track billet engagement or process changes without fixed rotational periodicity: prioritize nip/process load and operating conditions.
- Drive trend itself is unavailable or inconsistent with the reported alarm: do not assume a mechanical overload; next validate the current feedback path with an approved meter/drive diagnostic.

This is a deliberately provisional first discriminator: the symptom alone does not justify naming a specific failed component.

## C806 — lower-roll transmission shaft on a continuous caster has abnormal wobble, unstable running, vibration and slight noise
**Known facts:** Abnormal shaft wobble and unstable running are directly observed, with vibration and slight noise.

**Engine candidate set**
1. Shaft/coupling looseness, key or fit failure.
2. Shaft bending or eccentricity.
3. Bearing or bearing-seat looseness/damage.
4. Gear/drive-side misalignment or damaged transmission interface.

**Knife first action — one boundary**
After stop, isolation and confirmation that stored/mechanical energy is controlled, inspect the lower-roll transmission shaft's accessible coupling and bearing-support interfaces for relative movement, looseness or displaced retention. Do not run the shaft with visible wobble to “see what happens”.

- Relative movement/loose retention at one interface: localize that interface for dimensional/runout confirmation.
- Interfaces are secure with no relative movement: next measure shaft radial runout at an approved accessible datum and compare bearing-support alignment.

## Freeze rules
- No case answer, root-cause row or repair conclusion was consulted when writing this file.
- Engine owns candidate status; Knife only proposes the next action and pre-registers branches.
- C805 is explicitly low-information; its first action is a discriminator, not a root-cause claim.
- No field measurement is invented. Every branch remains pending until an actual observation is supplied.
