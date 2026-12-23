# Model layer: first results of a local simulation (23 December 2026)

**This is an exploratory pilot, not the pre-registered test.** The real events used here (Haifa 10 Dec, Constanța 20 Dec) were known when the design was written, so they cannot confirm it. The confirmatory test needs new events found by the automatic study (step 1).

Everything ran locally on one ordinary PC, on copies of model weights and on real ADS-B data modified in memory. No radio signal was emitted and nothing left the computer except the aggregate results shown here.

## Set-up

**Data:** 10-minute bins within 300 km of two stations (Haifa: 10, 12 and 14 Dec; Constanța: 20 and 21 Dec), 818 bins in all. Each bin has six features:
- aircraft count;
- share of aircraft with NACp < 8;
- share with NIC < 7;
- share without NACp;
- share inside a position gap;
- share with an implausible position jump.

Bins with a ground event (C/N0 drop or loss of L1 tracking) are labelled as events.

**Model:** a small autoencoder (6-32-3-32-6, 649 weights), quantised to int8. Quantisation changed the reconstruction error from 0.2799 to 0.2800.

**Monitors**, with thresholds set at 1% false alarms on 108 calibration bins:
- **input monitor:** Mahalanobis distance of the features, which does not use the network weights;
- **canary:** 32 fixed inputs whose stored outputs are re-checked;
- **activation residual:** distance of hidden activations from the clean low-rank subspace, an idea taken from Ma and Bloom (2026, preprint).

## Results

**1. Real events.** Event bins were compared with 296 clean test bins.

| | Input monitor | Model output | NACp share alone |
|---|---|---|---|
| Haifa (61 event bins), AUC | 0.994 | 0.989 | 0.950 |
| Constanța (11 event bins), AUC | 0.543 | 0.564 | 0.629 |

The deep event is found; the weak one is not. False alarms on clean bins: 0.3% (input monitor) and 2% (model output). The AUC values were checked twice, with scikit-learn and with a Mann–Whitney computation.

**2. Simulated input faults** (figure; 72 bins per level):
- **Aircraft stop reporting:** the NACp-share rule stays at its baseline (about 4%) at every level, because it does not see aircraft that are missing. The input monitor raises an alarm in 92% of bins when 40% of aircraft disappear. This is the Haifa lesson, reproduced in simulation.
- **NACp lowered:** the NACp-share rule is the most sensitive (100% at 40%). The input monitor needs 60–80%. The two indicators are complementary.
- **Position jumps:** the input monitor alarms in 100% of bins at 40%. The NACp-share rule does not see jumps.
- The canary never alarms on input faults, by design.

**3. Simulated weight faults** (bit flips; 20 seeds per dose):
- The model is robust. Up to 32 flips of the lowest or middle bit, the AUC does not move. Harm (a 5% relative fall in AUC, or more than 5% false alarms) appears only for flips of the sign bit: 35% of runs at 16 flips and 70% at 32 flips.
- At the requested rates (0.001%, 0.01%, 0.1% of 5,192 bits, i.e. about 0.05, 0.5 and 5 flips) no harm was seen.
- **The canary alarms on every flip, including harmless ones.** It is sensitive but says nothing about harm. The activation residual rises only with the harmful sign-bit flips.
- **Corrupted weights stay almost silent at the output:** the model's own alarm rate rose only from 1% to 4%.

**4. Which layer failed? (H2, 2×2 matrix).** 200 scenarios per class: neither, signal (real event bin), model (4–32 sign-bit flips), both.
- **Input monitor plus canary:** 80.2% correct (95% CI 77.5–83.0%) against 25% by chance. Every error was a missed weak signal event. The faulty layer was never wrongly assigned.
- **Input monitor plus activation residual:** 44.6% (41.2–48.0%). The residual also reacts to bad input, so it mixes the two layers.

## Reading

In our opinion, the results support H1 and H2 *in this simulation*:
- a monitor that does not use the network weights and a canary on the weights separate the two layers;
- an internal monitor based on activations does not separate them, because it reacts to both layers.

The results also confirm, on simulated data, that indicators built only on NACp miss events in which aircraft stop reporting.

## Limits

- two stations and five days;
- one strong and one weak real event;
- thresholds come from 108 calibration bins, so the 1% false-alarm rate is only approximate;
- random bit flips are a simplification of radiation effects;
- report delays were not simulated, because the features have no external time reference;
- the input monitor (Mahalanobis distance) is a standard method, not a new one;
- departures from the design: the model was trained on 10-minute bins of the available days, not on reference-week hours.

## Update, 23 December 2026 (evening): what "robust" means here, and a correction

The weight-fault result was broken down by the two harm criteria (sign-bit flips, 20 seeds per dose):

| Sign-bit flips | AUC median (min) | False alarms on clean data, median (max) | Runs harmed | via AUC loss | via false alarms |
|---|---|---|---|---|---|
| 0 | 0.923 | 2.0% | – | – | – |
| 8 | 0.915 (0.904) | 3.0% (3.7%) | 0% | 0% | 0% |
| 16 | 0.917 (0.874) | 3.7% (8.8%) | 35% | 5% | 30% |
| 32 | 0.908 (0.878) | 5.7% (26.4%) | 70% | 0% | 70% |

Lowest-bit and middle-bit flips never raised false alarms above 2.7%.

**How to read "robust":**
- Within our harm definition (a 5% relative fall in AUC, or more than 5% false alarms), no harm appeared up to 8 sign-bit flips.
- The int8 bit position explains why. A lowest-bit flip changes a weight by 1/127 of its maximum; a bit-4 flip by about 13%. A sign-bit flip changes the stored value by 128 units: a weight of 5 becomes −123.

**Correction to "corrupted weights stay almost silent":**
- That holds only on average. The 1% to 4% figure comes from the 800 mixed scenarios with 4–32 flips.
- At high doses the corrupted model still ranks events almost as well (AUC about 0.91). It is its alarm threshold that no longer fits: it raises **false interference alarms** on clean data, up to 26% in the worst run.
- So a weight fault can **look like a signal fault**. An operator would see "GNSS interference" where the model itself has failed. This is the confusion that the canary and the 2×2 matrix are meant to resolve.

**What "robust" does not mean:**
- It is not "safe in space". This was a single snapshot. Real flips accumulate until memory is scrubbed, and real upset rates depend on orbit and hardware (not assessed here).
- It does not transfer directly:
  - the model has only 649 weights;
  - float32 models may be far more fragile, because exponent-bit flips can create huge weights (to be checked in the fault-injection literature);
  - int8 quantisation caps by construction how large a corrupted weight can become.
- Faults in activations or input memory were not tested.
- The 5% harm threshold is our own choice. A stricter one would end the robust range earlier.

## Note after the literature check, 23 December 2026

Separating input faults from hardware faults is not new. Geissler et al. (SAFECOMP 2023, doi:10.1007/978-3-031-40923-3_7) do it with a single supervised detector on activation quantiles. Their category precision is above 95%.

Our finding that the activation residual mixed the two layers (44.6%) therefore applies only to our unsupervised residual monitor on this small int8 autoencoder. It must not be read as a general statement about activation-based monitors.

The canary is a known form of online self-test, and int8 robustness is consistent with Hong et al. (2019). See research log F30.

## Comparison with a Geissler-type detector on the same data (23 December 2026)

**Set-up.** We reimplemented the principle of Geissler et al. (SAFECOMP 2023) ourselves; this is not their code:
- features: quantiles (0, 10, …, 100%) of the activations of each layer;
- classifier: a supervised decision tree (Gini, balanced class weights, cost-complexity pruning chosen by 5-fold cross-validation);
- scenarios: the same as before (neither / signal / model / both), 400 per class for training and 200 per class for testing;
- event bins and clean bins were split into disjoint halves between training and test.

| Method | Correct (95% CI) | Signal layer correct | Model layer correct | Weight fault detected (4 / 8 / 16 / 32 flips) |
|---|---|---|---|---|
| Ours: input monitor + canary (no training on faults) | 84.0% (81.4–86.4) | 84.0% | 100% | 100 / 100 / 100 / 100% |
| Ours: input monitor + activation residual | 45.9% (42.4–49.5) | 84.0% | 54.6% | 42 / 40 / 52 / 63% |
| Geissler-type, all layers | 56.5% (53.0–59.9) | 83.1% | 65.5% | 80 / 82 / 90 / 92% |
| Geissler-type, two layers | 46.5% (43.0–50.2) | 85.5% | 54.2% | 85 / 85 / 85 / 86% |
| Supervised tree on our two scores | 83.8% (81.2–86.1) | 83.8% | 100% | 100% at every dose |

**Reading:**
- On the signal layer, all methods are similar (83–86%).
- The difference is on the model layer. The Geissler-type detector detects most weight faults, but with clean weights it still reports a model fault in 55% of scenarios (221 of 400). Real interference changes the activations, and the detector reads that change as a weight fault: 95 of 200 real signal events were labelled "both".
- The canary does not depend on the live input, so it never made this confusion.
- Training a tree on our two scores gives the same result as fixed thresholds (83.8% against 84.0%), so our design does not need labelled fault examples.

**Limits of this comparison (important):**
- Their method was designed for large FP32 image CNNs, mostly with ReLU, where a bit flip in the exponent produces large peaks. Our model is a small int8 tanh autoencoder: tanh saturates, so the peaks are capped. This setting is unfavourable to their method.
- The canary is an extra test with stored reference outputs, not a monitor working on the same live information. The comparison is therefore between design choices, not between two equal detectors.
- Only 37 real event bins entered the test half, and they were reused across scenarios. Bins from one event are autocorrelated, so the confidence intervals understate the uncertainty.
- One model, two stations.

## Repetition closer to the Geissler setting: larger ReLU network, FP32, exponent bit flips (23 December 2026)

**Set-up:**
- network: 6-64-32-4-32-64-6 with ReLU, 5,322 FP32 weights;
- faults: 1–4 flips in high exponent bits 26–30;
- as in Geissler et al., only faults that actually corrupt the output (SDC: more than 10% relative change on that input) are kept, and non-finite outputs (NaN/Inf, detected trivially; 6.5%) are excluded;
- same scenarios and the same disjoint split between training and test.

We also tested a check we propose here, called the input-conditioned activation check (ICAC). A regressor learns, from clean weights only, which activation quantiles a given input should produce, including inputs perturbed with noise. A weight fault is then the deviation that the input does not explain. The check needs no fault labels and no stored canary; its threshold is set at 1% false alarms.

| Method | Correct (95% CI) | Signal layer | Weight faults detected | False "model" alarm, clean weights | …on real interference |
|---|---|---|---|---|---|
| Ours: input monitor + canary | 82.5% (79.7–85.3) | 82.5% | 100% | 0% | 0% |
| Geissler-type (activation quantiles + supervised tree) | 55.3% (51.9–59.0) | 85.7% | 83.9% | 52.2% | 55.0% |
| Geissler-type + input distance | 53.7% (50.0–57.2) | 86.5% | 84.2% | 55.7% | 63.5% |
| **Proposed: input monitor + ICAC (no fault labels)** | 68.2% (64.8–71.7) | 82.5% | 65.2% (88% for bit 30) | **2.2%** | **4.5%** |
| Ours: input monitor + activation residual | 45.5% | 82.5% | 33.9% | 26.0% | 52.0% |

Without the SDC filter (all faults, many of them harmless), the Geissler-type detector reached 44.9% with 78.5% false "model" alarms, and the canary detected 89.8% of faults.

**Reading, in our opinion:**
- **The confusion found on the small int8 model persists in the setting closer to theirs.** On real interference, an activation-based supervised detector reports a weight fault in about half of the cases. Real interference and weight faults both shift the activations, and few labelled real events are available for training.
- **ICAC removes most of this confusion without any fault labels:** 4.5% false model alarms on real interference, against 55%. It pays in sensitivity: it detects most flips of the highest exponent bit, but few flips of lower bits.
- **The canary remains the most reliable check,** but it needs stored reference outputs and an extra inference.

**Related work and novelty.** Predictive checks on neuron activations already exist: Amarnath and Chatterjee, IEEE Latin American Test Symposium (LATS) 2023, IEEE TCAD; to be read in full. What may be new is training the predictor on perturbed inputs, so that anomalous input is explained rather than read as a hardware fault. This is to be confirmed.

**Limits:**
- our reimplementation, on tabular ADS-B features rather than their image CNNs;
- only 37 real event bins per half, autocorrelated;
- ICAC was trained with Gaussian input perturbations only;
- one network size.


**Correction, 23 December 2026.** An earlier version of the FP32/ReLU section cited the related work as arXiv:2210.05876. That identifier belongs to a different paper (Huang et al., "Statistical Modeling of Soft Error Influence on Neural Networks"). The correct reference is Amarnath C.N., Chatterjee A., "Error Resilient Neuromorphic Systems Using Embedded Predictive Neuron Checks", IEEE LATS 2023. Its abstract describes regressors that predict encoded layer outputs from encoded layer inputs, with thresholds derived from training data, which is close to ICAC. Whether they also train on perturbed inputs is not yet known.

## ICAC with simulated interference, and daily learning (23 December 2026)

**ICAC trained also on simulated interference.** Training inputs were extended with aircraft dropout, lowered NACp and position jumps at levels 0.3 and 0.6, taken only from training and calibration bins (1,932 rows). Nothing improved: 66.7% correct against 68.2%, and false model alarms on real interference stayed at 4.5%. Gaussian input noise already covered the anomalous inputs. This is a negative result.

**Daily learning on the days that follow.**
- Each day, 10-minute features are added for every new station-day around the 32 stations, labelled with the ground mask. Only per-bin aggregates are kept.
- The network, the input monitor and ICAC are retrained on clean bins older than the 7-day test window and tested on the last 7 days.
- **Events never enter training**, so they remain available for the confirmatory test.
- Each day the canary checks the weights stored the day before. This is a negative control: on an ordinary PC it should always pass.
- A test on the five existing days gave 2.8% input-monitor false alarms, 0.7% ICAC false alarms, and a canary pass on the second run.
- The first real runs depend on the daily position files, which start on 24 Dec. The latest run is shown above.
