# Two-layer integrity design: GNSS signal and AI model (pre-registered, 23 December 2026)

This design is fixed **before** any experiment is run. The commit date on this platform serves as its pre-registration. It is a teaching and research design (MRA Master's programme, UCB Târgu Jiu).

## Hypothesis

A system that relies on positioning (PNT) and on an AI model can degrade silently on **two layers**:

- **Signal layer:** GNSS is jammed, but the receiver still outputs a position.
- **Model layer:** weights are corrupted, for example by radiation-induced bit flips, but the model still outputs an answer.

**H1.** Each layer needs its own separate monitor. Neither layer can be assumed healthy.

**H2.** Combining the two monitors **identifies which layer is faulty** better than either monitor alone.

The parallel was inspired by Ma and Bloom (2026), arXiv:2610.27621. It is a preprint and has not been peer-reviewed. It is used as framing only, not as validation.

## Design choices

**C1. The two layers must be physically coupled.** If we choose when bit flips are injected, their coincidence with jamming days is zero by construction. Design adopted: the model takes ADS-B/GNSS features as input. Jamming corrupts the model's input; simulated radiation corrupts its weights.

**C2. No "alarm only when both layers agree" rule.** That rule suits the air–sea–ground package, where independent sensors confirm the same phenomenon. Here there are two different faults. Each monitor alarms on its own, and the 2×2 matrix identifies the faulty layer.

**C3. Dose means rate and bit position.** In int8, a flip of the sign or most significant bit does much more damage than a flip of the least significant bit.

**C4. Dose–response curves are not new in themselves.** Fault-injection campaigns in neural networks are established practice; the literature is still to be reviewed. The proposed contribution is to **separate input faults from weight faults on real interference data**.

**C5. The signal layer is validated against real labels:** events confirmed independently at ground stations.

## Model layer

**Model.** A small int8-quantised autoencoder or classifier on hourly features per cell:
- share of aircraft with NACp < 8;
- aircraft with positions;
- position-gap rate;
- median NIC;
- change from the same hour on earlier days.

It is trained on clean hours: reference-week hours with no ground event.

**Monitors:**
- **M-input:** how far the live input lies from the training distribution. Detects a degraded signal.
- **M-weights (canary):** a fixed set of reference inputs with stored outputs, run periodically, plus the residual of activations from the low-rank subspace of clean activations. Detects corrupted weights whatever the input.

## Controlled injections

**Model layer:**
- separate copies of the saved clean weights;
- bit-flip rates of 0.001%, 0.01% and 0.1% of weight bits;
- bit positions: sign/MSB, middle, LSB;
- 20 seeded repeats per combination, with seeds logged.

**Signal layer:**
- replay of real ADS-B data from a quiet day;
- degradations at known levels: lower NACp for a share of aircraft, **dropout of a share of aircraft**, position jumps, delays.

**Output:** P(alarm) against dose for each monitor, and the **silent zone**: doses at which performance falls by more than 5% while no alarm is raised.

## 2×2 matrix (teaching actions)

| | Model healthy (canary passes) | Model degraded (canary fails) |
|---|---|---|
| **Signal healthy** | Normal operation | Reload weights; mark earlier outputs as unreliable |
| **Signal degraded** | GNSS event: PRII alert, check ground control, alternative PNT | Reload weights first, then re-assess; check for a common cause such as space weather (source to be confirmed) |

## Tests and thresholds (fixed in advance)

- **Calibration:** each monitor's threshold is set at a 1% false-alarm rate on clean calibration data, never on test data.
- **Primary test, real signal layer:**
  - labels from the station-adjusted ground indicator (at least 10 epochs above the station's own reference-week maximum, or loss of L1 tracking);
  - ROC/AUC for M-input and PRII in cells within 0–300 km;
  - negative control: quiet-area stations.
- **Primary test, H2:** on mixed simulated scenarios (input fault, weight fault, both, neither), accuracy of identifying the faulty layer. Null hypothesis: chance (25%). Reported with a bootstrap 95% confidence interval.
- **Secondary, exploratory:** alarm coincidence against 2,000 circular shifts; dose–response by bit position.
- **Significance level:** α = 0.05.

## Daily monitoring

**Possible:**
- PRII, C/N0 and L1-loss at 32 stations. Already running.
- **Automatic study of each new L1-only or L1-loss event**, using the minute test, control days, position gaps, traffic synchrony and direction. Results are logged as "To test" until checked by hand. Not yet implemented.
- The model runs daily with M-input and the canary. On an ordinary PC the canary should always pass, so any M-weights alarm there is a false alarm. This is a useful negative control.

**Not possible:** observing real radiation damage daily. The PC is not exposed to radiation. Physical tests (development board, drone, particle beam) are a second stage needing separate funding.

## Data rules and limits

**Data rules:**
- aggregates only;
- no aircraft identifiers;
- no redistribution of GPSJam data;
- raw ADS-B archives are deleted after processing;
- EPN and IGS data are used with attribution;
- no source localisation or attribution.

**Limits:**
- one strong real event (Haifa) and one moderate event (Constanța), so the real-signal result is a case study;
- ground labels have their own errors (JPLM, CUSV);
- the model layer is validated in simulation only;
- random bit flips simplify real radiation effects;
- Projection Healing itself is not reproduced.

## Plan (estimated)

| Step | Work | Estimate |
|---|---|---|
| 1 | Automatic event study | ~1 week |
| 2 | Features, model, quantisation | ~1 week |
| 3 | Monitors and calibration | ~1 week |
| 4 | Injection campaign on both layers | 1–2 weeks |
| 5 | Validation, 2×2 matrix, report | ~1 week |

No new equipment or licences are needed.

## Note, 23 December 2026 (after the design was fixed)

The literature named in C4 was reviewed the same day; see research log F30. Separating input faults from weight faults has already been done with activation statistics (Geissler et al., SAFECOMP 2023). The design itself is unchanged.

The proposed contribution is narrowed to three points:
- real interference labels confirmed by ground stations;
- separation without training on labelled fault types;
- corrupted models raising false interference alarms.
